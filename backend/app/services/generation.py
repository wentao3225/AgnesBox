from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete
from typing import List, Optional, Dict, Any
from app.models.database import GenerationRecord
from app.core.utils import utcnow
import json


# 历史记录保留天数（超过即清理）
HISTORY_RETENTION_DAYS = 30


class GenerationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def purge_old_records(self, days: int = HISTORY_RETENTION_DAYS) -> int:
        """删除超过保留天数的记录，返回删除条数。"""
        cutoff = utcnow() - timedelta(days=days)
        result = await self.db.execute(
            delete(GenerationRecord).where(GenerationRecord.created_at < cutoff)
        )
        await self.db.commit()
        return result.rowcount or 0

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
        video_id: Optional[str] = None,
    ) -> GenerationRecord:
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
        processing_time: Optional[float] = None,
    ) -> Optional[GenerationRecord]:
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
            if status in ("completed", "failed"):
                record.completed_at = utcnow()

            await self.db.commit()
            await self.db.refresh(record)

        return record

    async def update_record_video_id(self, task_id: str, video_id: Optional[str]) -> None:
        """远端视频任务创建成功后回填 video_id，并把状态推进到 queued"""
        result = await self.db.execute(
            select(GenerationRecord).where(GenerationRecord.task_id == task_id)
        )
        record = result.scalar_one_or_none()
        if record:
            record.video_id = video_id
            record.status = "queued"
            await self.db.commit()
            await self.db.refresh(record)

    async def get_record(self, task_id: str) -> Optional[GenerationRecord]:
        result = await self.db.execute(
            select(GenerationRecord).where(GenerationRecord.task_id == task_id)
        )
        return result.scalar_one_or_none()

    async def get_records(
        self,
        type_filter: Optional[str] = None,
        status_filter: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> List[GenerationRecord]:
        query = select(GenerationRecord)
        if type_filter:
            query = query.where(GenerationRecord.type == type_filter)
        if status_filter:
            query = query.where(GenerationRecord.status == status_filter)
        query = query.order_by(GenerationRecord.created_at.desc())
        query = query.offset(skip).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_records_count(
        self,
        type_filter: Optional[str] = None,
        status_filter: Optional[str] = None,
    ) -> int:
        query = select(func.count(GenerationRecord.id))
        if type_filter:
            query = query.where(GenerationRecord.type == type_filter)
        if status_filter:
            query = query.where(GenerationRecord.status == status_filter)
        result = await self.db.execute(query)
        return result.scalar() or 0

    async def get_avg_processing_time(self) -> Optional[float]:
        query = select(func.avg(GenerationRecord.processing_time)).where(
            GenerationRecord.processing_time.isnot(None)
        )
        result = await self.db.execute(query)
        avg = result.scalar()
        return float(avg) if avg is not None else None

    async def get_statistics(self) -> Dict[str, Any]:
        total_count = await self.get_records_count()
        image_count = await self.get_records_count(type_filter="image")
        video_count = await self.get_records_count(type_filter="video")
        completed_count = await self.get_records_count(status_filter="completed")
        failed_count = await self.get_records_count(status_filter="failed")
        avg_time = await self.get_avg_processing_time()
        return {
            "total_count": total_count,
            "image_count": image_count,
            "video_count": video_count,
            "completed_count": completed_count,
            "failed_count": failed_count,
            "success_rate": round(completed_count / total_count, 4) if total_count else None,
            "avg_processing_time": round(avg_time, 2) if avg_time is not None else None,
        }
