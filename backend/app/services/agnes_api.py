import httpx
from typing import Optional, Dict, Any
from app.core.config import settings

VIDEO_V2_MODEL = "agnes-video-v2.0"
VIDEO_V25_MODELS = ("agnes-video-2.5", "agnes-video-2.5-flash")


def is_v2_video_model(model: str) -> bool:
    return model == VIDEO_V2_MODEL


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
        model: str = "agnes-image-2.0-flash",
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
        model: str = "agnes-video-v2.0",
        image_url: Optional[str] = None,
        height: int = 768,
        width: int = 1152,
        num_frames: int = 121,
        frame_rate: int = 24,
        negative_prompt: Optional[str] = None,
        keyframe_urls: Optional[list] = None,
        seconds: Optional[str] = "5",
        aspect_ratio: Optional[str] = "16:9",
        seed: Optional[int] = None,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"model": model, "prompt": prompt}

        if is_v2_video_model(model):
            payload["height"] = height
            payload["width"] = width
            payload["num_frames"] = num_frames
            payload["frame_rate"] = frame_rate
            if negative_prompt:
                payload["negative_prompt"] = negative_prompt
            if keyframe_urls:
                payload["extra_body"] = {"image": keyframe_urls, "mode": "keyframes"}
        elif is_v25_video_model(model):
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
