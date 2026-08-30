from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional, Dict, Any
from app.models.database import GenerationRecord
import json
from datetime import datetime

class GenerationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_record(
        self,
        task_id: str,
        model: str,
        type: str,
        prompt: str,
        image_size: Optional[str] = None,
        input_images: Optional[list] = None,
        video_duration: Optional[float] = None,
        video_resolution: Optional[str] = None,
        num_frames: Optional[int] = None,
        frame_rate: Optional[int] = None,
        video_id: Optional[str] = None
    ) -> GenerationRecord:
        """创建生成记录"""
        record = GenerationRecord(
            task_id=task_id,
            video_id=video_id,
            model=model,
            type=type,
            prompt=prompt,
            status="pending",
            image_size=image_size,
            input_images=json.dumps(input_images) if input_images else None,
            video_duration=video_duration,
            video_resolution=video_resolution,
            num_frames=num_frames,
            frame_rate=frame_rate
        )
        self.db.add(record)
        await self.db.commit()
        await self.db.refresh(record)
        return record

    async def update_record_status(
        self,
        task_id: str,
        status: str,
        result_url: Optional[str] = None,
        error_message: Optional[str] = None,
        processing_time: Optional[float] = None
    ) -> Optional[GenerationRecord]:
        """更新记录状态"""
        result = await self.db.execute(
            select(GenerationRecord).where(GenerationRecord.task_id == task_id)
        )
        record = result.scalar_one_or_none()
        
        if record:
            record.status = status
            if result_url:
                record.result_url = result_url
            if error_message:
                record.error_message = error_message
            if processing_time is not None:
                record.processing_time = processing_time
            if status in ["completed", "failed"]:
                record.completed_at = datetime.utcnow()
            
            await self.db.commit()
            await self.db.refresh(record)
        
        return record

    async def get_record(self, task_id: str) -> Optional[GenerationRecord]:
        """获取单条记录"""
        result = await self.db.execute(
            select(GenerationRecord).where(GenerationRecord.task_id == task_id)
        )
        return result.scalar_one_or_none()

    async def get_records(
        self,
        type_filter: Optional[str] = None,
        status_filter: Optional[str] = None,
        skip: int = 0,
        limit: int = 50
    ) -> List[GenerationRecord]:
        """获取记录列表"""
        query = select(GenerationRecord)
        
        if type_filter:
            query = query.where(GenerationRecord.type == type_filter)
        if status_filter:
            query = query.where(GenerationRecord.status == status_filter)
            
        query = query.order_by(GenerationRecord.created_at.desc())
        query = query.offset(skip).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_records_count(
        self,
        type_filter: Optional[str] = None,
        status_filter: Optional[str] = None
    ) -> int:
        """获取记录总数"""
        query = select(func.count(GenerationRecord.id))
        
        if type_filter:
            query = query.where(GenerationRecord.type == type_filter)
        if status_filter:
            query = query.where(GenerationRecord.status == status_filter)
            
        result = await self.db.execute(query)
        return result.scalar()

    async def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        total_count = await self.get_records_count()
        image_count = await self.get_records_count(type_filter="image")
        video_count = await self.get_records_count(type_filter="video")
        
        return {
            "total_count": total_count,
            "image_count": image_count,
            "video_count": video_count
        }