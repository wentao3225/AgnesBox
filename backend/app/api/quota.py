from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.core.config import settings
from app.models.database import GenerationRecord
from app.services.teleai_api import TELEAI_IMAGE_MODEL, TELEAI_VIDEO_MODEL

router = APIRouter()


@router.get("/teleai")
async def teleai_quota(db: AsyncSession = Depends(get_db)):
    """星辰免费额度本地台账：总量来自配置，消耗取自本系统成功生成记录。

    官方无公开额度查询接口，此为本系统自统计口径，可能因在其他系统直接调用而偏高（余量偏乐观）。
    """
    image_used = (
        await db.execute(
            select(func.count()).where(
                GenerationRecord.model == TELEAI_IMAGE_MODEL,
                GenerationRecord.status == "completed",
            )
        )
    ).scalar_one()

    video_used = (
        await db.execute(
            select(func.coalesce(func.sum(GenerationRecord.video_duration), 0)).where(
                GenerationRecord.model == TELEAI_VIDEO_MODEL,
                GenerationRecord.status == "completed",
            )
        )
    ).scalar_one()

    image_total = settings.TELEAI_IMAGE_QUOTA_TOTAL
    video_total = settings.TELEAI_VIDEO_QUOTA_TOTAL

    return {
        "image": {
            "total": image_total,
            "used": image_used,
            "remaining": max(image_total - image_used, 0),
        },
        "video": {
            "total": video_total,
            "used": round(float(video_used), 1),
            "remaining": round(max(video_total - float(video_used), 0), 1),
        },
    }
