from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from typing import Optional, List
from pydantic import BaseModel
from app.core.database import get_db
from app.services.generation import GenerationService
from app.models.database import GenerationRecord

router = APIRouter()

class BatchDeleteRequest(BaseModel):
    task_ids: List[str]

@router.get("/list")
async def get_generation_list(
    type: Optional[str] = Query(None, description="筛选类型: image 或 video"),
    status: Optional[str] = Query(None, description="筛选状态: pending, processing, completed, failed"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: AsyncSession = Depends(get_db)
):
    """获取生成记录列表"""
    generation_service = GenerationService(db)
    
    skip = (page - 1) * page_size
    records = await generation_service.get_records(
        type_filter=type,
        status_filter=status,
        skip=skip,
        limit=page_size
    )
    
    total = await generation_service.get_records_count(
        type_filter=type,
        status_filter=status
    )
    
    return {
        "items": [record.to_dict() for record in records],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size
    }

@router.get("/detail/{task_id}")
async def get_generation_detail(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    """获取生成记录详情"""
    generation_service = GenerationService(db)
    record = await generation_service.get_record(task_id)
    
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
    
    return record.to_dict()

@router.get("/statistics")
async def get_statistics(
    db: AsyncSession = Depends(get_db)
):
    """获取统计信息"""
    generation_service = GenerationService(db)
    stats = await generation_service.get_statistics()
    return stats

@router.delete("/{task_id}")
async def delete_generation_record(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    """删除生成记录"""
    generation_service = GenerationService(db)
    record = await generation_service.get_record(task_id)
    
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
    
    await generation_service.db.delete(record)
    await generation_service.db.commit()
    
    return {"message": "记录已删除"}

@router.post("/batch-delete")
async def batch_delete_records(
    request: BatchDeleteRequest,
    db: AsyncSession = Depends(get_db)
):
    """批量删除生成记录"""
    if not request.task_ids:
        raise HTTPException(status_code=400, detail="请选择要删除的记录")
    
    result = await db.execute(
        delete(GenerationRecord).where(GenerationRecord.task_id.in_(request.task_ids))
    )
    await db.commit()
    
    return {"message": f"已删除 {result.rowcount} 条记录"}