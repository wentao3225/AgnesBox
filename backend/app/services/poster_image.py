"""帖子卡片功能的生图服务：按 provider 分发到百炼或 Agnes。
- bailian: 阿里云百炼 DashScope 同步多模态端点（非 OpenAI images 协议）
- agnes:   复用 app.services.agnes_api 的客户端（size 用档位 + ratio）
"""
from typing import Optional, Dict, Any

import httpx

from app.core.config import settings
from app.services.agnes_api import agnes_client

IMAGE_PROVIDERS = ("bailian", "agnes")


def model_name(provider: str) -> str:
    """返回 provider 对应的具体生图模型名（历史记录 model 列用）。"""
    if provider == "bailian":
        return settings.BAILIAN_IMAGE_MODEL
    if provider == "agnes":
        return settings.POSTER_IMAGE_MODEL_AGNES
    raise ValueError(f"未知生图 provider: {provider}（可选: {', '.join(IMAGE_PROVIDERS)}）")

# 竖版 9:16：百炼用 "宽*高" 星号格式（DashScope 协议），Agnes 用档位 + 宽高比
BAILIAN_SIZE = "720*1280"
AGNES_SIZE = "1K"
AGNES_RATIO = "9:16"


async def generate_image(
    prompt: str,
    provider: str = "bailian",
) -> Dict[str, Any]:
    """生成一张竖版卡片图，返回 {"url": ...}；失败抛异常。"""
    if provider == "bailian":
        return await _generate_bailian(prompt)
    if provider == "agnes":
        result = await agnes_client.generate_image(
            prompt=prompt,
            size=AGNES_SIZE,
            model=settings.POSTER_IMAGE_MODEL_AGNES,
            ratio=AGNES_RATIO,
        )
        items = result.get("data") or []
        url = items[0].get("url") if items else None
        if not url:
            raise RuntimeError(f"Agnes 生图返回结果为空: {str(result)[:200]}")
        return {"url": url}
    raise ValueError(f"未知生图 provider: {provider}（可选: {', '.join(IMAGE_PROVIDERS)}）")


async def _generate_bailian(prompt: str) -> Dict[str, Any]:
    if not settings.BAILIAN_API_KEY:
        raise ValueError("未配置 BAILIAN_API_KEY（config/.env），无法使用百炼生图模型")

    # DashScope 同步多模态端点（千问图像系列不支持 OpenAI images 协议的老域名）
    # 文档：千问-图像生成与编辑 API 参考 → DashScope 同步调用
    payload = {
        "model": settings.BAILIAN_IMAGE_MODEL,
        "input": {
            "messages": [{"role": "user", "content": [{"text": prompt}]}]
        },
        "parameters": {
            "size": BAILIAN_SIZE,
            "n": 1,
            "prompt_extend": False,  # 提示词已含完整文字内容，禁止改写
            "watermark": False,
        },
    }
    url = f"{settings.BAILIAN_BASE_URL.rstrip('/')}/services/aigc/multimodal-generation/generation"
    async with httpx.AsyncClient(timeout=httpx.Timeout(300.0, connect=10.0)) as client:
        resp = await client.post(
            url,
            headers={
                "Authorization": f"Bearer {settings.BAILIAN_API_KEY}",
                "Content-Type": "application/json",
            },
            json=payload,
        )
    if not resp.is_success:
        raise RuntimeError(f"百炼生图失败 [{resp.status_code}]: {resp.text[:300]}")

    data = resp.json()
    try:
        content = data["output"]["choices"][0]["message"]["content"]
        url_value = next(item["image"] for item in content if item.get("image"))
    except (KeyError, IndexError, StopIteration, TypeError):
        raise RuntimeError(f"百炼生图返回结果为空: {str(data)[:300]}")
    return {"url": url_value}
