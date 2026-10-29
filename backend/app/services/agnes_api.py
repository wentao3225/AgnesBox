import httpx
from typing import Optional, Dict, Any
from app.core.config import settings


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

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()


agnes_client = AgnesAPIClient()
