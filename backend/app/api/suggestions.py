"""灵感建议接口：从 data/suggestions.json 随机抽取若干条，供生成页展示。

建议内容与代码分离，想增删改直接编辑 JSON 文件即可（无需改代码）。
"""
import json
import random
from pathlib import Path

from fastapi import APIRouter, HTTPException

router = APIRouter()

_DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "suggestions.json"
_ALLOWED_TYPES = ("image", "video")
COUNT = 5


def _load() -> dict:
    with open(_DATA_FILE, encoding="utf-8") as f:
        return json.load(f)


@router.get("/{type}")
async def get_suggestions(type: str):
    if type not in _ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail=f"不支持的类型: {type}（可选: {', '.join(_ALLOWED_TYPES)}）")

    items = _load().get(type, [])
    if not items:
        return {"items": []}
    # 随机抽取，不足 COUNT 条时全部返回
    return {"items": random.sample(items, min(COUNT, len(items)))}
