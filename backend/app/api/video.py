from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import List, Optional
import json
from app.core.database import get_db
from app.core.utils import utcnow
from app.models.database import iso_utc
from app.services.agnes_api import (
    agnes_client,
    is_v25_video_model,
    FREE_VIDEO_MODELS,
)
from app.services.teleai_api import (
    teleai_client,
    is_teleai_model,
    TELEAI_VIDEO_MODEL,
)
from app.services.generation import GenerationService
import uuid
import time
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

# 状态查询失败日志限流：断网等场景下轮询很频繁，同类错误 60 秒内只记录一次
_LAST_STATUS_ERROR_LOG = 0.0

VIDEO_MODES = ("text", "keyframe", "reference")
# 星兴视频只支持文生视频与首尾帧
TELEAI_VIDEO_MODES = ("text", "keyframe")

# 放行白名单：Agnes 免费模型 + 星辰免费模型
ALLOWED_VIDEO_MODELS = FREE_VIDEO_MODELS + (TELEAI_VIDEO_MODEL,)


class VideoGenerationRequest(BaseModel):
    prompt: str
    model: str = "agnes-video-2.5-flash"
    seconds: Optional[str] = "5"
    aspect_ratio: Optional[str] = "16:9"
    seed: Optional[int] = None
    mode: str = "text"
    first_frame: Optional[str] = None
    last_frame: Optional[str] = None
    images: Optional[List[str]] = None
    audios: Optional[List[str]] = None
    # 星兴 Xing-Video2.0 专用
    resolution: Optional[str] = None
    audio: Optional[bool] = None
    watermark: Optional[bool] = None


class VideoGenerationResponse(BaseModel):
    task_id: str
    video_id: str
    status: str
    message: str


def _build_status_response(record, progress=None):
    if progress is None:
        progress = (
            100 if record.status == "completed"
            else 50 if record.status in ("processing", "in_progress", "queued")
            else 0
        )
    return {
        "task_id": record.task_id,
        "status": record.status,
        "result_url": record.result_url,
        "video_duration": record.video_duration,
        "video_resolution": record.video_resolution,
        "progress": progress,
        "created_at": iso_utc(record.created_at),
        "completed_at": iso_utc(record.completed_at),
    }


@router.post("/generate", response_model=VideoGenerationResponse)
async def generate_video(
    request: VideoGenerationRequest,
    db: AsyncSession = Depends(get_db),
):
    # 只放行当前免费的视频模型。前端下拉框 disabled 挡不住直调 API，
    # 直调付费模型会真实扣费，故在此兜底拦截；必须在落库前抛，避免留下无意义的 pending 记录。
    is_teleai = is_teleai_model(request.model)
    if request.model not in ALLOWED_VIDEO_MODELS:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的视频模型: {request.model}（当前放行免费模型: {', '.join(ALLOWED_VIDEO_MODELS)}）",
        )
    allowed_modes = TELEAI_VIDEO_MODES if is_teleai else VIDEO_MODES
    if request.mode not in allowed_modes:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的视频模式: {request.mode}（可选: {', '.join(allowed_modes)}）",
        )
    if not is_teleai and not is_v25_video_model(request.model):
        raise HTTPException(status_code=400, detail=f"不支持的视频模型: {request.model}")

    task_id = f"vid_{uuid.uuid4().hex[:16]}"
    generation_service = GenerationService(db)

    # 媒体引用存入 input_images（JSON），仅用于历史追溯，前端不展示
    media = {}
    if request.mode == "keyframe":
        if request.first_frame:
            media["first_frame"] = request.first_frame
        if request.last_frame:
            media["last_frame"] = request.last_frame
    elif request.mode == "reference":
        if request.images:
            media["images"] = request.images
        if request.audios:
            media["audios"] = request.audios

    await generation_service.create_record(
        task_id=task_id,
        model=request.model,
        type="video",
        prompt=request.prompt,
        input_images=json.dumps(media, ensure_ascii=False) if media else None,
        video_duration=float(request.seconds or "5"),
        video_resolution=request.aspect_ratio or "16:9",
    )

    try:
        if is_teleai:
            video_id = await teleai_client.create_video_task(
                prompt=request.prompt,
                duration=float(request.seconds or "5"),
                resolution=request.resolution or "720P",
                ratio=request.aspect_ratio,
                seed=request.seed,
                first_frame=request.first_frame,
                last_frame=request.last_frame,
                audio=request.audio if request.audio is not None else True,
                watermark=bool(request.watermark),
            )
        else:
            result = await agnes_client.create_video_task(
                prompt=request.prompt,
                model=request.model,
                seconds=request.seconds,
                aspect_ratio=request.aspect_ratio,
                seed=request.seed,
                mode=request.mode,
                first_frame=request.first_frame,
                last_frame=request.last_frame,
                images=request.images,
                audios=request.audios,
            )
            video_id = result.get("video_id") or result.get("id") or result.get("task_id")
        await generation_service.update_record_video_id(task_id=task_id, video_id=video_id)

        return VideoGenerationResponse(
            task_id=task_id,
            video_id=video_id,
            status="queued",
            message="视频生成任务已创建",
        )

    except Exception as e:
        logger.exception("视频任务创建异常")
        await generation_service.update_record_status(
            task_id=task_id,
            status="failed",
            error_message=str(e),
        )
        raise HTTPException(status_code=500, detail=f"视频生成任务创建失败: {str(e)}")


@router.get("/status/{task_id}")
async def get_video_status(
    task_id: str,
    db: AsyncSession = Depends(get_db),
):
    generation_service = GenerationService(db)
    record = await generation_service.get_record(task_id)
    if not record:
        raise HTTPException(status_code=404, detail="任务不存在")

    if record.status in ("completed", "failed"):
        return _build_status_response(record)

    try:
        if is_teleai_model(record.model):
            result = await teleai_client.get_video_result(record.video_id or record.task_id)
        else:
            query_id = record.video_id or record.task_id
            model_name = record.model if is_v25_video_model(record.model) else None
            result = await agnes_client.get_video_result(query_id, model_name=model_name)

        new_status = result.get("status", record.status)
        progress = result.get("progress", 0)
        result_url = result.get("url")

        if new_status != record.status or result_url:
            processing_time = None
            if new_status in ("completed", "failed") and record.created_at:
                processing_time = (utcnow() - record.created_at).total_seconds()

            await generation_service.update_record_status(
                task_id=task_id,
                status=new_status,
                result_url=result_url,
                error_message=result.get("error") if new_status == "failed" else None,
                processing_time=processing_time,
            )
            record.status = new_status
            if result_url:
                record.result_url = result_url

        return _build_status_response(record, progress=progress)

    except Exception as e:
        global _LAST_STATUS_ERROR_LOG
        now = time.time()
        if now - _LAST_STATUS_ERROR_LOG >= 60:
            _LAST_STATUS_ERROR_LOG = now
            logger.warning(
                "查询视频状态失败 task_id=%s: %s（同类错误 60 秒内只记录一次）", task_id, e
            )
        return _build_status_response(record)
