import httpx
from typing import Optional, Dict, Any
from app.core.config import settings

VIDEO_V25_MODELS = ("agnes-video-2.5", "agnes-video-2.5-flash")

# 仅含当前免费的视频模型，用作 generate 的放行白名单。
# 与上面的 VIDEO_V25_MODELS 严格区分：那个只判断"是否 2.5 系列"，
# 用来拼 seconds/aspect_ratio/size 参数、以及历史记录的状态轮询，
# 不代表允许调用——付费的 agnes-video-2.5 也属于 2.5 系列。
FREE_VIDEO_MODELS = ("agnes-video-2.5-flash",)


def is_v25_video_model(model: str) -> bool:
    return model in VIDEO_V25_MODELS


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
        response.raise_for_status()
        return response.json()

    async def create_video_task(
        self,
        prompt: str,
        model: str = "agnes-video-2.5-flash",
        seconds: Optional[str] = "5",
        aspect_ratio: Optional[str] = "16:9",
        seed: Optional[int] = None,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"model": model, "prompt": prompt}

        if is_v25_video_model(model):
            payload["seconds"] = seconds
            payload["aspect_ratio"] = aspect_ratio
            payload["mode"] = "text"
            payload["size"] = "720P"
            if seed is not None:
                payload["seed"] = seed

        client = await self._get_client()
        response = await client.post(
            f"{self.base_url}/v1/videos",
            headers=self.headers,
            json=payload,
        )
        response.raise_for_status()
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
        response = await client.get(
            f"{self.base_url}/agnesapi",
            headers=self.headers,
            params=params,
        )
        response.raise_for_status()
        return response.json()

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()


agnes_client = AgnesAPIClient()
