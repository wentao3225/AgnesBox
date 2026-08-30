from fastapi import APIRouter
from app.api import image, video, history

api_router = APIRouter()

api_router.include_router(image.router, prefix="/image", tags=["图片生成"])
api_router.include_router(video.router, prefix="/video", tags=["视频生成"])
api_router.include_router(history.router, prefix="/history", tags=["历史记录"])