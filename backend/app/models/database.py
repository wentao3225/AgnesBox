from datetime import datetime
from typing import Optional
from sqlalchemy import Column, Integer, String, Text, DateTime, Float
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    pass


def iso_utc(dt: Optional[datetime]) -> Optional[str]:
    """naive UTC 时间转 ISO 字符串；补 Z 后缀标记 UTC，前端才能正确换算本地时区"""
    return dt.isoformat() + "Z" if dt else None


class GenerationRecord(Base):
    __tablename__ = "generation_records"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(String(100), unique=True, index=True)
    video_id = Column(String(100), nullable=True)
    model = Column(String(100), nullable=False)
    type = Column(String(20), nullable=False)  # "image" or "video"
    prompt = Column(Text, nullable=False)
    status = Column(String(20), default="pending")
    result_url = Column(Text, nullable=True)  # 结果 URL 或 base64 data URI（可能超长）
    error_message = Column(Text, nullable=True)

    # 图片特有字段
    image_size = Column(String(20), nullable=True)
    input_images = Column(Text, nullable=True)

    # 视频特有字段
    video_duration = Column(Float, nullable=True)
    video_resolution = Column(String(20), nullable=True)
    num_frames = Column(Integer, nullable=True)
    frame_rate = Column(Integer, nullable=True)

    # 消耗详情
    processing_time = Column(Float, nullable=True)

    # 时间戳（SQLite CURRENT_TIMESTAMP 为 naive UTC）
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    completed_at = Column(DateTime, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "task_id": self.task_id,
            "video_id": self.video_id,
            "model": self.model,
            "type": self.type,
            "prompt": self.prompt,
            "status": self.status,
            "result_url": self.result_url,
            "error_message": self.error_message,
            "image_size": self.image_size,
            "input_images": self.input_images,
            "video_duration": self.video_duration,
            "video_resolution": self.video_resolution,
            "num_frames": self.num_frames,
            "frame_rate": self.frame_rate,
            "processing_time": self.processing_time,
            "created_at": iso_utc(self.created_at),
            "updated_at": iso_utc(self.updated_at),
            "completed_at": iso_utc(self.completed_at),
        }
