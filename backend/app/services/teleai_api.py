"""星辰 TeleAI（天翼 AI 开放平台）图片/视频客户端。

与 agnes_api 平级，参数模型与 Agnes 差异较大，故独立实现：
- 图片 Xing-Image2.0：POST /aipaas/mllm/v1/aiGeneratedImage/multimodal，
  return_mode=1 拉模式，用 seq_id 作为 requestId 轮询
  GET /aipaas/lm/v1/asyncResult/query。
- 视频 Xing-Video2.0（接口 model 必须传版本号 Xing-Video2.1）：
  POST /v1/services/aigc/video-generation/video-synthesis，
  用 GET /v1/tasks/{task_id} 轮询。
- 结果都是带签名的资源路径（不含域名），下载前需拼接星河代理前缀。
"""
import asyncio
import time
import uuid
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import settings

TELEAI_IMAGE_MODEL = "xing-image-2.0"
TELEAI_VIDEO_MODEL = "xing-video-2.0"
TELEAI_MODELS = (TELEAI_IMAGE_MODEL, TELEAI_VIDEO_MODEL)

# 产品名 Xing-Video2.0，但接口要求的 model 是版本号，二者对应同一算法
TELEAI_VIDEO_API_MODEL = "Xing-Video2.1"
TELEAI_IMAGE_TASK_ID = 10001

# 签名资源下载代理前缀（返回的 out_image / video_url 需拼在它后面）
FILE_PROXY_BASE = "https://api-maas.teleai.com.cn/aipaas-file/lm"

POLL_INTERVAL = 3.0
IMAGE_POLL_TIMEOUT = 120.0
VIDEO_QUERY_TIMEOUT = httpx.Timeout(15.0, connect=5.0)


def is_teleai_model(model: str) -> bool:
    return model in TELEAI_MODELS


def _full_url(path: str) -> str:
    """把签名资源路径补成可访问的完整 URL。"""
    if not path:
        return path
    if path.startswith(("http://", "https://")):
        return path
    return f"{FILE_PROXY_BASE}/{path.lstrip('/')}"


class TeleAIAPIError(Exception):
    def __init__(self, status_code: int, code: str = "", message: str = ""):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"[{code}] {message}" if code else message)


def _raise_for_status(response: httpx.Response) -> None:
    if response.is_success:
        return
    code, message = "", response.reason_phrase
    try:
        body = response.json()
    except Exception:
        body = None
    if isinstance(body, dict):
        code = str(body.get("code") or body.get("respCode") or "")
        message = (
            body.get("message")
            or body.get("msg")
            or (body.get("error") or {}).get("message")
            or message
        )
    raise TeleAIAPIError(response.status_code, code, message)


class TeleAIAPIClient:
    def __init__(self):
        self.base_url = settings.TELEAI_API_BASE_URL
        self.api_key = settings.TELEAI_API_KEY
        self.app_id = settings.TELEAI_APP_ID
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        # 回告文档要求公网调用携带 X-APP-ID；未配置时不发送该头
        if self.app_id:
            self.headers["X-APP-ID"] = self.app_id
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(60.0, connect=10.0),
                limits=httpx.Limits(max_connections=20, max_keepalive_connections=5),
            )
        return self._client

    # ---------- 图片 ----------

    async def _submit_image(
        self,
        prompt: str,
        resolution_ratio: List[int],
        quality: str = "normal",
        add_logo: bool = False,
    ) -> str:
        """提交图片任务，返回 seq_id（即回查用的 requestId）。"""
        payload: Dict[str, Any] = {
            "seq_id": uuid.uuid4().hex,
            "task_id": TELEAI_IMAGE_TASK_ID,
            "prompt": prompt,
            "batch_size": 1,
            "resolution_ratio": resolution_ratio,
            "return_mode": 1,
            "add_logo": add_logo,
            "extra_message": [
                {"key": "quality", "value": quality},
                {"key": "task", "value": "t2i"},
            ],
        }
        client = await self._get_client()
        response = await client.post(
            f"{self.base_url}/aipaas/mllm/v1/aiGeneratedImage/multimodal",
            headers=self.headers,
            json=payload,
        )
        _raise_for_status(response)
        body = response.json()
        # flag=1 / code=10000 才算受理成功
        if body.get("flag") == 0 or str(body.get("code")) not in ("10000", ""):
            raise TeleAIAPIError(
                response.status_code,
                str(body.get("code") or ""),
                body.get("message") or "图片任务提交失败",
            )
        return payload["seq_id"]

    async def get_image_result(self, seq_id: str) -> Dict[str, Any]:
        """查询图片任务。返回 {status, url, error}，status 为 completed/failed/running。"""
        client = await self._get_client()
        response = await client.get(
            f"{self.base_url}/aipaas/lm/v1/asyncResult/query",
            headers=self.headers,
            params={"requestId": seq_id},
            timeout=VIDEO_QUERY_TIMEOUT,
        )
        _raise_for_status(response)
        body = response.json()
        code = str(body.get("code") or "")

        # 中间态：任务处理中（继续轮询，非错误）
        if code == "990003" and "任务处理中" in (body.get("message") or ""):
            return {"status": "running", "url": None, "error": None}

        data = body.get("data") or {}
        status_code = data.get("status")
        if code == "10000" and body.get("flag") == 1:
            if status_code == 2:
                out_image = (data.get("task_result") or {}).get("out_image") or []
                url = _full_url(out_image[0]) if out_image else None
                if not url:
                    return {"status": "failed", "url": None, "error": "返回结果为空"}
                return {"status": "completed", "url": url, "error": None}
            if status_code == 3:
                return {"status": "failed", "url": None, "error": body.get("message") or "图片生成失败"}
            return {"status": "running", "url": None, "error": None}

        return {"status": "failed", "url": None, "error": body.get("message") or f"查询失败({code})"}

    async def generate_image(
        self,
        prompt: str,
        resolution_ratio: Optional[List[int]] = None,
        quality: str = "normal",
        add_logo: bool = False,
        timeout: float = IMAGE_POLL_TIMEOUT,
    ) -> str:
        """提交并轮询图片任务，返回完整图片 URL。超时抛 TeleAIAPIError。"""
        seq_id = await self._submit_image(
            prompt=prompt,
            resolution_ratio=resolution_ratio or [1, 1],
            quality=quality,
            add_logo=add_logo,
        )
        deadline = time.time() + timeout
        while time.time() < deadline:
            await asyncio.sleep(POLL_INTERVAL)
            result = await self.get_image_result(seq_id)
            if result["status"] == "completed":
                return result["url"]
            if result["status"] == "failed":
                raise TeleAIAPIError(0, "", result["error"] or "图片生成失败")
        raise TeleAIAPIError(0, "", f"图片生成超时（{timeout:.0f}秒）")

    # ---------- 视频 ----------

    async def create_video_task(
        self,
        prompt: str,
        duration: float = 5.0,
        resolution: str = "720P",
        ratio: Optional[str] = None,
        seed: Optional[int] = None,
        first_frame: Optional[str] = None,
        last_frame: Optional[str] = None,
        audio: bool = True,
        watermark: bool = False,
        prompt_extend: bool = True,
    ) -> str:
        media = []
        if first_frame:
            media.append({"type": "first_frame", "url": first_frame})
        if last_frame:
            media.append({"type": "last_frame", "url": last_frame})

        input_body: Dict[str, Any] = {"prompt": prompt}
        if media:
            input_body["media"] = media

        parameters: Dict[str, Any] = {
            "resolution": resolution,
            "duration": float(duration),
            "prompt_extend": prompt_extend,
            "watermark": watermark,
            "audio": audio,
        }
        # ratio 仅文生视频（无图片输入）时生效
        if ratio and not media:
            parameters["ratio"] = ratio
        if seed is not None:
            parameters["seed"] = seed

        payload = {
            "model": TELEAI_VIDEO_API_MODEL,
            "input": input_body,
            "parameters": parameters,
        }
        client = await self._get_client()
        response = await client.post(
            f"{self.base_url}/v1/services/aigc/video-generation/video-synthesis",
            headers=self.headers,
            json=payload,
        )
        _raise_for_status(response)
        body = response.json()
        task_id = (body.get("output") or {}).get("task_id")
        if not task_id:
            raise TeleAIAPIError(response.status_code, "", body.get("message") or "视频任务创建失败")
        return task_id

    async def get_video_result(self, task_id: str) -> Dict[str, Any]:
        """查询视频任务，映射为统一结构 {status, progress, url, error}。"""
        client = await self._get_client()
        response = await client.get(
            f"{self.base_url}/v1/tasks/{task_id}",
            headers=self.headers,
            timeout=VIDEO_QUERY_TIMEOUT,
        )
        _raise_for_status(response)
        body = response.json()
        output = body.get("output") or {}
        raw = (output.get("task_status") or "").upper()

        if raw == "SUCCEEDED":
            url = _full_url(output.get("video_url") or "")
            usage = body.get("usage") or {}
            duration = usage.get("output_video_duration")
            return {
                "status": "completed",
                "progress": 100,
                "url": url or None,
                "error": None,
                "duration": duration,
            }
        if raw == "FAILED":
            return {
                "status": "failed",
                "progress": 0,
                "url": None,
                "error": output.get("message") or body.get("message") or "视频生成失败",
            }
        if raw == "RUNNING":
            return {"status": "processing", "progress": 50, "url": None, "error": None}
        return {"status": "queued", "progress": 0, "url": None, "error": None}

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()


teleai_client = TeleAIAPIClient()
