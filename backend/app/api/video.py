from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional, List
from app.core.database import get_db
from app.services.agnes_api import agnes_client
from app.services.generation import GenerationService
import uuid
import time

router = APIRouter()

class VideoGenerationRequest(BaseModel):
    prompt: str
    model: str = "agnes-video-v2.0"
    # V2.0 参数
    image_url: Optional[str] = None
    height: Optional[int] = 768
    width: Optional[int] = 1152
    num_frames: Optional[int] = 121
    frame_rate: Optional[int] = 24
    negative_prompt: Optional[str] = None
    keyframe_urls: Optional[List[str]] = None
    # 2.5 Flash 参数
    seconds: Optional[str] = "5"
    aspect_ratio: Optional[str] = "16:9"
    seed: Optional[int] = None

class VideoGenerationResponse(BaseModel):
    task_id: str
    video_id: str
    status: str
    message: str

@router.post("/generate", response_model=VideoGenerationResponse)
async def generate_video(
    request: VideoGenerationRequest,
    db: AsyncSession = Depends(get_db)
):
    """生成视频"""
    try:
        # 调用Agnes API创建视频任务
        result = await agnes_client.create_video_task(
            prompt=request.prompt,
            model=request.model,
            # V2.0 参数
            image_url=request.image_url,
            height=request.height,
            width=request.width,
            num_frames=request.num_frames,
            frame_rate=request.frame_rate,
            negative_prompt=request.negative_prompt,
            keyframe_urls=request.keyframe_urls,
            # 2.5 Flash 参数
            seconds=request.seconds,
            aspect_ratio=request.aspect_ratio,
            seed=request.seed
        )
        
        task_id = result.get("task_id")
        video_id = result.get("video_id") or result.get("id") or task_id
        
        print(f"[DEBUG] 创建视频任务: task_id={task_id}, video_id={video_id}")
        
        # 计算视频时长
        if request.model == "agnes-video-v2.0":
            video_duration = request.num_frames / request.frame_rate
            video_resolution = f"{request.width}x{request.height}"
        else:
            # 2.5 Flash 使用 seconds 参数
            video_duration = float(request.seconds)
            video_resolution = request.aspect_ratio
        
        # 创建生成记录
        generation_service = GenerationService(db)
        await generation_service.create_record(
            task_id=task_id,
            video_id=video_id,
            model=request.model,
            type="video",
            prompt=request.prompt,
            video_duration=video_duration,
            video_resolution=video_resolution,
            num_frames=request.num_frames if request.model == "agnes-video-v2.0" else None,
            frame_rate=request.frame_rate if request.model == "agnes-video-v2.0" else None
        )
        
        return VideoGenerationResponse(
            task_id=task_id,
            video_id=video_id,
            status="queued",
            message="视频生成任务已创建"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"视频生成任务创建失败: {str(e)}")

@router.get("/status/{task_id}")
async def get_video_status(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    """获取视频生成状态"""
    try:
        generation_service = GenerationService(db)
        record = await generation_service.get_record(task_id)
        
        if not record:
            raise HTTPException(status_code=404, detail="任务不存在")
        
        # 如果状态还没完成，查询最新状态
        if record.status not in ["completed", "failed"]:
            try:
                # 使用 video_id 查询，而不是 task_id
                query_id = record.video_id if record.video_id else record.task_id
                # 2.5 Flash 需要传 model_name
                model_name = record.model if "2.5" in record.model else None
                print(f"[DEBUG] 查询视频状态: task_id={task_id}, video_id={record.video_id}, model={record.model}, model_name={model_name}")
                result = await agnes_client.get_video_result(query_id, model_name=model_name)
                print(f"[DEBUG] Agnes API 返回: status={result.get('status')}, metadata={result.get('metadata')}")
                new_status = result.get("status", record.status)
                progress = result.get("progress", 0)
                
                # 提取 result_url
                result_url = None
                if result.get("metadata", {}).get("url"):
                    result_url = result["metadata"]["url"]
                elif result.get("url"):
                    result_url = result["url"]
                
                print(f"[DEBUG] new_status={new_status}, result_url={result_url}")
                
                # 更新状态
                if new_status != record.status or result_url:
                    await generation_service.update_record_status(
                        task_id=task_id,
                        status=new_status,
                        result_url=result_url
                    )
                    record.status = new_status
                    if result_url:
                        record.result_url = result_url
                
                # 返回 API 返回的实际进度
                return {
                    "task_id": record.task_id,
                    "status": record.status,
                    "result_url": record.result_url,
                    "video_duration": record.video_duration,
                    "video_resolution": record.video_resolution,
                    "progress": progress,
                    "created_at": record.created_at.isoformat() if record.created_at else None,
                    "completed_at": record.completed_at.isoformat() if record.completed_at else None
                }
            except Exception as e:
                print(f"[DEBUG] 查询视频状态失败: {e}")
                import traceback
                traceback.print_exc()
                # 查询失败，返回现有状态
                pass
        
        return {
            "task_id": record.task_id,
            "status": record.status,
            "result_url": record.result_url,
            "video_duration": record.video_duration,
            "video_resolution": record.video_resolution,
            "progress": 100 if record.status == "completed" else (50 if record.status == "processing" else 0),
            "created_at": record.created_at.isoformat() if record.created_at else None,
            "completed_at": record.completed_at.isoformat() if record.completed_at else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取状态失败: {str(e)}")
