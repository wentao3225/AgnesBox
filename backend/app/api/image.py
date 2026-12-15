from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional, List
from app.core.database import get_db
from app.services.agnes_api import agnes_client
from app.services.teleai_api import teleai_client, is_teleai_model
from app.services.generation import GenerationService
import uuid
import time
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


class ImageGenerationRequest(BaseModel):
    prompt: str
    size: str = "1024x1024"
    model: str = "agnes-image-2.5-flash"
    image_urls: Optional[List[str]] = None
    return_base64: bool = False
    ratio: Optional[str] = None
    # 星兴 Xing-Image2.0 专用
    resolution_ratio: Optional[List[int]] = None
    quality: Optional[str] = None
    add_logo: Optional[bool] = None


class ImageGenerationResponse(BaseModel):
    task_id: str
    status: str
    message: str
    result_url: Optional[str] = None


@router.post("/generate", response_model=ImageGenerationResponse)
async def generate_image(
    request: ImageGenerationRequest,
    db: AsyncSession = Depends(get_db),
):
    task_id = f"img_{uuid.uuid4().hex[:16]}"
    generation_service = GenerationService(db)

    # 星兴用比例字符串记录尺寸（如 "1:1"），Agnes 用档位（如 "1K"）
    is_teleai = is_teleai_model(request.model)
    ratio = request.resolution_ratio or [1, 1]
    image_size = f"{ratio[0]}:{ratio[1]}" if is_teleai else request.size

    try:
        await generation_service.create_record(
            task_id=task_id,
            model=request.model,
            type="image",
            prompt=request.prompt,
            image_size=image_size,
            input_images=request.image_urls,
        )

        start_time = time.time()

        if is_teleai:
            # 星兴是异步任务，这里内部轮询直到出图，前端无需改交互
            result_url = await teleai_client.generate_image(
                prompt=request.prompt,
                resolution_ratio=ratio,
                quality=request.quality or "normal",
                add_logo=bool(request.add_logo),
            )
            processing_time = time.time() - start_time
            await generation_service.update_record_status(
                task_id=task_id,
                status="completed",
                result_url=result_url,
                processing_time=processing_time,
            )
            # 已停用本地备份：只保留云端 URL（避免图片长期占用服务器磁盘）
            return ImageGenerationResponse(
                task_id=task_id,
                status="completed",
                message="图片生成成功",
                result_url=result_url,
            )

        result = await agnes_client.generate_image(
            prompt=request.prompt,
            size=request.size,
            model=request.model,
            image_urls=request.image_urls,
            return_base64=request.return_base64,
            ratio=request.ratio,
        )
        processing_time = time.time() - start_time

        if result and result.get("data"):
            image_data = result["data"][0]
            result_url = image_data.get("url") or f"data:image/png;base64,{image_data.get('b64_json', '')}"

            await generation_service.update_record_status(
                task_id=task_id,
                status="completed",
                result_url=result_url,
                processing_time=processing_time,
            )
            # 已停用本地备份：只保留云端 URL（避免图片长期占用服务器磁盘）

            return ImageGenerationResponse(
                task_id=task_id,
                status="completed",
                message="图片生成成功",
                result_url=result_url,
            )

        await generation_service.update_record_status(
            task_id=task_id,
            status="failed",
            error_message="API返回结果为空",
        )
        raise HTTPException(status_code=500, detail="图片生成失败")

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("图片生成异常")
        await generation_service.update_record_status(
            task_id=task_id,
            status="failed",
            error_message=str(e),
        )
        raise HTTPException(status_code=500, detail=f"图片生成失败: {str(e)}")
