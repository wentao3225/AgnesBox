from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import delete
from typing import Optional, List
from pydantic import BaseModel, Field
from app.core.database import get_db
from app.services import local_store
from app.services.generation import GenerationService
from app.models.database import GenerationRecord

router = APIRouter()

MAX_BATCH_DELETE = 50


class BatchDeleteRequest(BaseModel):
    task_ids: List[str] = Field(..., max_length=MAX_BATCH_DELETE)


@router.get("/list")
async def get_generation_list(
    type: Optional[str] = Query(None, description="筛选类型: image, video"),
    status: Optional[str] = Query(None, description="筛选状态: pending, completed, failed"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: AsyncSession = Depends(get_db),
):
    generation_service = GenerationService(db)
    # 每次进入历史页顺带清理超过保留期的旧记录（不依赖重启）
    await generation_service.purge_old_records()
    skip = (page - 1) * page_size

    records = await generation_service.get_records(
        type_filter=type,
        status_filter=status,
        skip=skip,
        limit=page_size,
    )
    total = await generation_service.get_records_count(
        type_filter=type,
        status_filter=status,
    )

    # 列表只做一次目录索引，且不回传云端 URL（云端结果在详情里按需取），
    # 避免逐条 glob 拖慢接口、也减小响应体积。
    local_index = local_store.build_local_index()

    def _preview_url(record) -> Optional[str]:
        name = local_index.get(record.task_id)
        return f"/images/{name}" if name else None

    return {
        "items": [
            {**record.to_dict(), "result_url": _preview_url(record)}
            for record in records
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    }


@router.get("/detail/{task_id}")
async def get_generation_detail(
    task_id: str,
    db: AsyncSession = Depends(get_db),
):
    generation_service = GenerationService(db)
    record = await generation_service.get_record(task_id)
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
    return {**record.to_dict(), "result_url": local_store.resolve(record.task_id, record.result_url)}


@router.get("/statistics")
async def get_statistics(db: AsyncSession = Depends(get_db)):
    generation_service = GenerationService(db)
    return await generation_service.get_statistics()


@router.delete("/{task_id}")
async def delete_generation_record(
    task_id: str,
    db: AsyncSession = Depends(get_db),
):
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
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        delete(GenerationRecord).where(GenerationRecord.task_id.in_(request.task_ids))
    )
    await db.commit()
    return {"message": f"已删除 {result.rowcount} 条记录"}


@router.post("/clear-failed")
async def clear_failed_records(db: AsyncSession = Depends(get_db)):
    """一键清除全部失败记录（视频队列满等失败重试会产生大量噪音记录）"""
    result = await db.execute(
        delete(GenerationRecord).where(GenerationRecord.status == "failed")
    )
    await db.commit()
    return {"deleted": result.rowcount, "message": f"已清除 {result.rowcount} 条失败记录"}
