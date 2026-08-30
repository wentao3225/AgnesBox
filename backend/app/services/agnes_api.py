import httpx
import json
from typing import Optional, Dict, Any
from app.core.config import settings

class AgnesAPIClient:
    def __init__(self):
        self.base_url = settings.AGNES_API_BASE_URL
        self.api_key = settings.AGNES_API_KEY
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    async def generate_image(
        self,
        prompt: str,
        size: str = "1024x1024",
        model: str = "agnes-image-2.0-flash",
        image_urls: Optional[list] = None,
        return_base64: bool = False,
        ratio: Optional[str] = None
    ) -> Dict[str, Any]:
        """生成图片"""
        payload = {
            "model": model,
            "prompt": prompt,
            "size": size,
            "return_base64": return_base64
        }
        
        # Image 2.1 Flash 支持 ratio 参数
        if ratio:
            payload["ratio"] = ratio
        
        if image_urls:
            payload["extra_body"] = {
                "image": image_urls,
                "response_format": "url"
            }
        else:
            payload["extra_body"] = {
                "response_format": "url"
            }

        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                f"{self.base_url}/v1/images/generations",
                headers=self.headers,
                json=payload
            )
            response.raise_for_status()
            return response.json()

    async def create_video_task(
        self,
        prompt: str,
        model: str = "agnes-video-v2.0",
        # V2.0 参数
        image_url: Optional[str] = None,
        height: int = 768,
        width: int = 1152,
        num_frames: int = 121,
        frame_rate: int = 24,
        negative_prompt: Optional[str] = None,
        keyframe_urls: Optional[list] = None,
        # 2.5 Flash 参数
        seconds: Optional[str] = "5",
        aspect_ratio: Optional[str] = "16:9",
        seed: Optional[int] = None
    ) -> Dict[str, Any]:
        """创建视频生成任务"""
        payload = {
            "model": model,
            "prompt": prompt
        }
        
        if model == "agnes-video-v2.0":
            # V2.0 使用 width/height/num_frames/frame_rate
            payload["height"] = height
            payload["width"] = width
            payload["num_frames"] = num_frames
            payload["frame_rate"] = frame_rate
            
            if negative_prompt:
                payload["negative_prompt"] = negative_prompt
                
            if keyframe_urls:
                payload["extra_body"] = {
                    "image": keyframe_urls,
                    "mode": "keyframes"
                }
        elif model == "agnes-video-2.5-flash":
            # 2.5 Flash 使用 seconds/aspect_ratio/seed
            payload["seconds"] = seconds
            payload["aspect_ratio"] = aspect_ratio
            payload["mode"] = "text"
            payload["size"] = "720P"  # Flash 固定 720P
            
            if seed is not None:
                payload["seed"] = seed

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.base_url}/v1/videos",
                headers=self.headers,
                json=payload
            )
            response.raise_for_status()
            return response.json()

    async def get_video_result(
        self,
        video_id: str,
        model_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """获取视频生成结果"""
        params = {"video_id": video_id}
        if model_name:
            params["model_name"] = model_name

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.get(
                f"{self.base_url}/agnesapi",
                headers=self.headers,
                params=params
            )
            response.raise_for_status()
            return response.json()

    async def get_video_result_legacy(self, task_id: str) -> Dict[str, Any]:
        """使用旧版API获取视频结果"""
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.get(
                f"{self.base_url}/v1/videos/{task_id}",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()

agnes_client = AgnesAPIClient()
