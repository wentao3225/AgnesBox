import httpx
from typing import Optional, Dict, Any
from app.core.config import settings

VIDEO_V25_MODELS = ("agnes-video-2.5", "agnes-video-2.5-flash")

# 仅含当前免费的视频模型，用作 generate 的放行白名单。
# 与 VIDEO_V25_MODELS 严格区分：付费的 agnes-video-2.5 也属于 2.5 系列，
# 只用于判断参数拼装，不代表允许调用（直调会真实扣费）。
FREE_VIDEO_MODELS = ("agnes-video-2.5-flash",)


def is_v25_video_model(model: str) -> bool:
    return model in VIDEO_V25_MODELS


class AgnesAPIError(Exception):
    """上游返回的非 2xx 响应。

    Agnes 会把失败原因放在响应体 JSON 里，例如视频队列打满时返回
    ``{"code": "video_queue_full", "message": "视频队列已满，请稍后重试"}``。
    而 httpx 的 ``raise_for_status()`` 只抛状态行、丢弃响应体，导致真正的
    原因到不了调用方，用户只能看到 "503 Service Unavailable" 加一段英文链接。
    本异常负责把 code 与 message 原样带回来。
    """

    def __init__(self, status_code: int, code: str = "", message: str = ""):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"[{code}] {message}" if code else message)


def _raise_for_status(response: httpx.Response) -> None:
    """非 2xx 时抛 AgnesAPIError，尽量带上响应体里的 code 与可读 message。"""
    if response.is_success:
        return

    # 兜底到状态行，响应体缺失/非 JSON/结构未知时仍能给出信息
    code, message = "", response.reason_phrase
    try:
        body = response.json()
    except Exception:
        body = None

    if isinstance(body, dict):
        # 实际观察到两种错误结构：
        #   {"code": "...", "message": "..."}              （/v1/videos）
        #   {"error": {"code": "", "message": "未提供令牌"}} （鉴权失败）
        err = body.get("error") if isinstance(body.get("error"), dict) else {}
        code = body.get("code") or err.get("code") or ""
        message = body.get("message") or err.get("message") or message

    raise AgnesAPIError(response.status_code, code, message)


class AgnesAPIClient:
    def __init__(self):
        self.base_url = settings.AGNES_API_BASE_URL
        self.api_key = settings.AGNES_API_KEY
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(300.0, connect=10.0),
                limits=httpx.Limits(max_connections=20, max_keepalive_connections=5),
            )
        return self._client

    async def generate_image(
        self,
        prompt: str,
        size: str = "1024x1024",
        model: str = "agnes-image-2.5-flash",
        image_urls: Optional[list] = None,
        return_base64: bool = False,
        ratio: Optional[str] = None,
    ) -> Dict[str, Any]:
        payload = {
            "model": model,
            "prompt": prompt,
            "size": size,
            "return_base64": return_base64,
            "extra_body": {"response_format": "url"},
        }

        if ratio:
            payload["ratio"] = ratio

        if image_urls:
            payload["extra_body"]["image"] = image_urls

        client = await self._get_client()
        response = await client.post(
            f"{self.base_url}/v1/images/generations",
            headers=self.headers,
            json=payload,
        )
        _raise_for_status(response)
        return response.json()

    async def create_video_task(
        self,
        prompt: str,
        model: str = "agnes-video-2.5-flash",
        seconds: Optional[str] = "5",
        aspect_ratio: Optional[str] = "16:9",
        seed: Optional[int] = None,
        mode: str = "text",
        first_frame: Optional[str] = None,
        last_frame: Optional[str] = None,
        images: Optional[list] = None,
        audios: Optional[list] = None,
    ) -> Dict[str, Any]:
        # mode=text 不允许任何媒体字段；keyframe 用首尾帧；reference 用参考图/音频
        payload: Dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "mode": mode,
            "size": "720P",
            "seconds": seconds,
            "aspect_ratio": aspect_ratio,
        }
        if seed is not None:
            payload["seed"] = seed
        if mode == "keyframe":
            if first_frame:
                payload["first_frame"] = first_frame
            if last_frame:
                payload["last_frame"] = last_frame
        elif mode == "reference":
            if images:
                payload["images"] = images
            if audios:
                payload["audios"] = audios

        client = await self._get_client()
        response = await client.post(
            f"{self.base_url}/v1/videos",
            headers=self.headers,
            json=payload,
        )
        _raise_for_status(response)
        return response.json()

    async def get_video_result(
        self,
        video_id: str,
        model_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {"video_id": video_id}
        if model_name:
            params["model_name"] = model_name

        client = await self._get_client()
        # 状态查询用短超时：断网/上游抖动时快速失败，避免长期占用连接池（曾导致 PoolTimeout 刷屏）
        response = await client.get(
            f"{self.base_url}/agnesapi",
            headers=self.headers,
            params=params,
            timeout=httpx.Timeout(15.0, connect=5.0),
        )
        _raise_for_status(response)
        return response.json()

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()


agnes_client = AgnesAPIClient()
