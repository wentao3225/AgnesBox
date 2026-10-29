from fastapi import APIRouter
from app.api import image, history, poster

api_router = APIRouter()

api_router.include_router(image.router, prefix="/image", tags=["图片生成"])
api_router.include_router(history.router, prefix="/history", tags=["历史记录"])
api_router.include_router(poster.router, prefix="/poster", tags=["帖子卡片"])