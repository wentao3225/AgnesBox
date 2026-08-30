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

class ImageGenerationRequest(BaseModel):
    prompt: str
    size: str = "1024x1024"
    model: str = "agnes-image-2.0-flash"
    image_urls: Optional[List[str]] = None
    return_base64: bool = False
    ratio: Optional[str] = None

class ImageGenerationResponse(BaseModel):
    task_id: str
    status: str
    message: str
    result_url: Optional[str] = None

@router.post("/generate", response_model=ImageGenerationResponse)
async def generate_image(
    request: ImageGenerationRequest,
    db: AsyncSession = Depends(get_db)
):
    """生成图片"""
    try:
        # 生成任务ID
        task_id = f"img_{uuid.uuid4().hex[:16]}"
        
        # 创建生成记录
        generation_service = GenerationService(db)
        await generation_service.create_record(
            task_id=task_id,
            model=request.model,
            type="image",
            prompt=request.prompt,
            image_size=request.size,
            input_images=request.image_urls
        )
        
        # 调用Agnes API
        start_time = time.time()
        result = await agnes_client.generate_image(
            prompt=request.prompt,
            size=request.size,
            model=request.model,
            image_urls=request.image_urls,
            return_base64=request.return_base64,
            ratio=request.ratio
        )
        processing_time = time.time() - start_time
        
        # 更新记录
        if result and result.get("data"):
            image_data = result["data"][0]
            result_url = image_data.get("url") or f"data:image/png;base64,{image_data.get('b64_json', '')}"
            
            await generation_service.update_record_status(
                task_id=task_id,
                status="completed",
                result_url=result_url,
                processing_time=processing_time
            )
            
            return ImageGenerationResponse(
                task_id=task_id,
                status="completed",
                message="图片生成成功",
                result_url=result_url
            )
        else:
            await generation_service.update_record_status(
                task_id=task_id,
                status="failed",
                error_message="API返回结果为空"
            )
            raise HTTPException(status_code=500, detail="图片生成失败")
            
    except Exception as e:
        # 更新失败状态
        if 'task_id' in locals():
            await generation_service.update_record_status(
                task_id=task_id,
                status="failed",
                error_message=str(e)
            )
        raise HTTPException(status_code=500, detail=f"图片生成失败: {str(e)}")
