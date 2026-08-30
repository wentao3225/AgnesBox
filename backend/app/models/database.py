from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime

Base = declarative_base()

class GenerationRecord(Base):
    __tablename__ = "generation_records"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(String(100), unique=True, index=True)
    video_id = Column(String(100), nullable=True)  # 视频ID，用于查询状态
    model = Column(String(100), nullable=False)
    type = Column(String(20), nullable=False)  # "image" or "video"
    prompt = Column(Text, nullable=False)
    status = Column(String(20), default="pending")  # pending, processing, completed, failed
    result_url = Column(String(500), nullable=True)
    error_message = Column(Text, nullable=True)
    
    # 图片特有字段
    image_size = Column(String(20), nullable=True)
    input_images = Column(Text, nullable=True)  # JSON数组
    
    # 视频特有字段
    video_duration = Column(Float, nullable=True)
    video_resolution = Column(String(20), nullable=True)
    num_frames = Column(Integer, nullable=True)
    frame_rate = Column(Integer, nullable=True)
    
    # 消耗详情
    processing_time = Column(Float, nullable=True)  # 秒
    
    # 时间戳
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    completed_at = Column(DateTime, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "task_id": self.task_id,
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
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None
        }