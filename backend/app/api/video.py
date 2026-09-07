from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional, List
from app.core.database import get_db
from app.core.utils import utcnow
from app.services.agnes_api import (
    agnes_client,
    is_v2_video_model,
    is_v25_video_model,
)
from app.services.generation import GenerationService
from app.models.database import iso_utc
import uuid
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


class VideoGenerationRequest(BaseModel):
    prompt: str
    model: str = "agnes-video-v2.0"
    # V2.0
    image_url: Optional[str] = None
    height: Optional[int] = 768
    width: Optional[int] = 1152
    num_frames: Optional[int] = 121
    frame_rate: Optional[int] = 24
    negative_prompt: Optional[str] = None
    keyframe_urls: Optional[List[str]] = None
    # 2.5 Flash
    seconds: Optional[str] = "5"
    aspect_ratio: Optional[str] = "16:9"
    seed: Optional[int] = None


class VideoGenerationResponse(BaseModel):
    task_id: str
    video_id: str
    status: str
    message: str


def _build_status_response(record, progress=None):
    if progress is None:
        progress = (
            100 if record.status == "completed"
            else 50 if record.status in ("processing", "in_progress")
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
    task_id = f"vid_{uuid.uuid4().hex[:16]}"
    generation_service = GenerationService(db)

    # 先按请求参数落库，保证外部 API 调用失败时也留下失败记录
    if is_v2_video_model(request.model):
        video_duration = (request.num_frames or 121) / (request.frame_rate or 24)
        video_resolution = f"{request.width or 1152}x{request.height or 768}"
        num_frames = request.num_frames
        frame_rate = request.frame_rate
    else:
        video_duration = float(request.seconds or "5")
        video_resolution = request.aspect_ratio or "16:9"
        num_frames = None
        frame_rate = None

    await generation_service.create_record(
        task_id=task_id,
        model=request.model,
        type="video",
        prompt=request.prompt,
        video_duration=video_duration,
        video_resolution=video_resolution,
        num_frames=num_frames,
        frame_rate=frame_rate,
    )

    try:
        result = await agnes_client.create_video_task(
            prompt=request.prompt,
            model=request.model,
            image_url=request.image_url,
            height=request.height or 768,
            width=request.width or 1152,
            num_frames=request.num_frames or 121,
            frame_rate=request.frame_rate or 24,
            negative_prompt=request.negative_prompt,
            keyframe_urls=request.keyframe_urls,
            seconds=request.seconds,
            aspect_ratio=request.aspect_ratio,
            seed=request.seed,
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
        query_id = record.video_id or record.task_id
        model_name = record.model if is_v25_video_model(record.model) else None
        logger.debug("查询视频状态: task_id=%s, video_id=%s, model=%s", task_id, record.video_id, record.model)

        result = await agnes_client.get_video_result(query_id, model_name=model_name)
        new_status = result.get("status", record.status)
        progress = result.get("progress", 0)

        result_url = None
        metadata = result.get("metadata") or {}
        if metadata.get("url"):
            result_url = metadata["url"]
        elif result.get("url"):
            result_url = result["url"]

        if new_status != record.status or result_url:
            processing_time = None
            if new_status in ("completed", "failed") and record.created_at:
                processing_time = (utcnow() - record.created_at).total_seconds()

            await generation_service.update_record_status(
                task_id=task_id,
                status=new_status,
                result_url=result_url,
                processing_time=processing_time,
            )
            record.status = new_status
            if result_url:
                record.result_url = result_url

        return _build_status_response(record, progress=progress)

    except Exception:
        logger.exception("查询视频状态失败")
        return _build_status_response(record)
