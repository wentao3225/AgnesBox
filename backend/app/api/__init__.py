from fastapi import APIRouter
from app.api import image, video, history, download, suggestions, quota

api_router = APIRouter()

api_router.include_router(image.router, prefix="/image", tags=["图片生成"])
api_router.include_router(video.router, prefix="/video", tags=["视频生成"])
api_router.include_router(history.router, prefix="/history", tags=["历史记录"])
api_router.include_router(download.router, prefix="/download", tags=["下载"])
api_router.include_router(suggestions.router, prefix="/suggestions", tags=["灵感建议"])
api_router.include_router(quota.router, prefix="/quota", tags=["额度"])