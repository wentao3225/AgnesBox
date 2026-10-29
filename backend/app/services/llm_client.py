"""帖子卡片功能的文本模型客户端（OpenAI 兼容 /chat/completions）。

支持 provider：
- xiaomi: 小米 MiMo API（base 含 /v1）
- agnes:  Agnes 中国站（base 不含 /v1，拼 /v1/chat/completions）
"""
import json
from typing import Optional, List, Dict, Any

import httpx

from app.core.config import settings

_client: Optional[httpx.AsyncClient] = None

LLM_PROVIDERS = ("xiaomi", "agnes")

_TIMEOUT = httpx.Timeout(180.0, connect=10.0)
_LIMITS = httpx.Limits(max_connections=10, max_keepalive_connections=5)


async def _get_client() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(timeout=_TIMEOUT, limits=_LIMITS)
    return _client


def _resolve(provider: str) -> tuple[str, str, str]:
    """返回 (endpoint_url, api_key, model)"""
    if provider == "xiaomi":
        if not settings.XIAOMI_API_KEY:
            raise ValueError("未配置 XIAOMI_API_KEY（config/.env），无法使用小米文本模型")
        url = f"{settings.XIAOMI_BASE_URL.rstrip('/')}/chat/completions"
        return url, settings.XIAOMI_API_KEY, settings.XIAOMI_LLM_MODEL
    if provider == "agnes":
        if not settings.AGNES_API_KEY:
            raise ValueError("未配置 AGNES_API_KEY（config/.env），无法使用 Agnes 文本模型")
        url = f"{settings.AGNES_API_BASE_URL.rstrip('/')}/v1/chat/completions"
        return url, settings.AGNES_API_KEY, settings.POSTER_LLM_MODEL_AGNES
    raise ValueError(f"未知文本模型 provider: {provider}（可选: {', '.join(LLM_PROVIDERS)}）")


async def chat(
    system: str,
    user: str,
    provider: str = "agnes",
    temperature: float = 0.7,
    max_tokens: int = 4096,
) -> str:
    """单轮对话，返回模型文本输出。"""
    url, api_key, model = _resolve(provider)
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    client = await _get_client()
    resp = await client.post(
        url,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json=payload,
    )
    if not resp.is_success:
        body = resp.text[:300]
        raise RuntimeError(f"文本模型调用失败 [{resp.status_code}]: {body}")

    data = resp.json()
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise RuntimeError(f"文本模型响应格式异常: {json.dumps(data, ensure_ascii=False)[:300]}")


def extract_json(text: str) -> Dict[str, Any]:
    """从模型输出中解析 JSON；容忍 markdown 代码块与多余前后缀文字。

    实测 LLM 偶尔会连续输出多份完整 JSON 对象，用 raw_decode 循环解码，
    取第一份非空结果。
    """
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
        cleaned = cleaned.strip()

    decoder = json.JSONDecoder()
    idx = cleaned.find("{")
    while idx != -1:
        try:
            obj, _ = decoder.raw_decode(cleaned[idx:])
            if isinstance(obj, dict) and obj:
                return obj
        except json.JSONDecodeError:
            pass
        idx = cleaned.find("{", idx + 1)
    raise ValueError(f"无法从模型输出中解析 JSON: {text[:300]}")


async def chat_json(
    system: str,
    user: str,
    provider: str = "agnes",
    temperature: float = 0.7,
) -> Dict[str, Any]:
    """chat 并解析 JSON 输出。"""
    text = await chat(system, user, provider=provider, temperature=temperature)
    return extract_json(text)


async def close():
    global _client
    if _client and not _client.is_closed:
        await _client.aclose()
