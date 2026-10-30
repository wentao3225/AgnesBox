"""帖子卡片：把清单式文字帖子转成系列爆款图文卡片。

流程：styles（LLM 出风格方案）→ 前端选定 → generate（LLM 分卡出提示词 → 生图模型逐卡生成）。
文本模型与生图模型由前端按 provider 传入（xiaomi/agnes、bailian/agnes），凭据在 config/.env。
"""
import asyncio
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services import llm_client
from app.services import local_store
from app.services import poster_image
from app.services.generation import GenerationService
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

# 生图并发上限：多卡时并行提速，同时避免触发平台限流（每分钟任务数限制）
IMAGE_CONCURRENCY = 3

STYLES_SYSTEM_PROMPT = """你是顶级社交媒体视觉设计师，擅长 X（Twitter）、小红书等平台的爆款图文卡片。
用户会给你一篇清单式文字帖子，你要为它设计 3 个差异明显的图文卡片风格方案。

要求：
1. 每个方案包含四个字段：id（英文短标识，如 bold-gradient）、name（中文风格名）、vibe（视觉氛围与配色描述）、layout（版式布局说明，含序号/分隔/重点高亮等清单排版手法）
2. 三个方案必须风格迥异（例如：高饱和渐变冲击风、极简留白信息图风、复古报刊杂志风等），追求爆款、流行、吸睛、独特
3. 必须为竖版 9:16 卡片考虑，突出清单条目的层次感

只输出 JSON，不要任何其他文字：
{"styles": [{"id": "...", "name": "...", "vibe": "...", "layout": "..."}, 共3个]}"""

CARDS_SYSTEM_PROMPT = """你是文生图提示词工程师兼版式编辑。把用户提供的清单式社交帖子制作成若干张竖版（9:16）图文卡片的生图提示词。

## 分卡规则
- 每张卡片最多承载 5 条要点或约 180 个汉字，宁可多分一张，不要挤
- 按原帖顺序分页，页码从 1 递增，整套卡片风格统一、有系列感
- 第一张可突出原帖主标题/开篇句（仅当原帖有）；不得编造原帖没有的文字内容

## 每张卡片 prompt 的写法（中文）
1. 开头点明竖版 9:16 社交图文卡片
2. 采用用户选定方案的风格（vibe）与排版（layout）描述；若方案中含"密集小字栏目""分类广告""假段落"一类会诱发生图模型编造文字的布局，必须改写为"以图形、纹理或留白替代文字装饰"
3. **完整嵌入该卡要绘制的全部文字**：将每条要点原文用引号包裹逐条列出，并明确要求"画面中文字与引号内文本完全一致，一字不差"
4. **防伪文字硬约束（必须逐字写进 prompt）**："画面中除上述引号内的文字外，不得出现任何其他汉字、字母、数字、单词、伪文字、假段落、假栏目、装饰性小字；未指定的区域一律留白或仅用图形纹理填充"——生图模型会自作主张补满版面，不写这条必出乱码
5. **字号与密度**：所有文字字号要大、醒目，行距宽松；明确禁止密集小字、多栏小字段落；说明文字哪怕较长也放大字号排成少量大行，宁可字大行疏，不要小字密排
6. **字体约束（必须写进 prompt）**：所有文字使用常见粗黑体/宋体等标准印刷字形，字大醒目、行距宽松；**禁止细线空心字、手写涂鸦体、哥特体、难以辨认的装饰字体**
7. 背景、配色、序号、分隔线等装饰元素本身不得包含文字
8. 结尾质量要求：中文文字清晰锐利、排版整洁、无错别字、无乱码、视觉高级、适合社交媒体传播

## 输出
只输出 JSON，不要任何其他文字：
{"cards": [{"page": 1, "prompt": "..."}, ...]}"""


class StyleOption(BaseModel):
    id: str
    name: str
    vibe: str
    layout: str


class StylesRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=8000)
    llm_provider: str = "agnes"


class StylesResponse(BaseModel):
    styles: List[StyleOption]


class GenerateRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=8000)
    style: StyleOption
    llm_provider: str = "agnes"
    image_provider: str = "bailian"


class CardResult(BaseModel):
    page: int
    prompt: str
    image_url: Optional[str] = None
    error: Optional[str] = None


class GenerateResponse(BaseModel):
    cards: List[CardResult]


@router.post("/styles", response_model=StylesResponse)
async def get_styles(request: StylesRequest):
    """第一步：让文本模型为帖子生成 3 个风格排版方案。"""
    try:
        data = await llm_client.chat_json(
            system=STYLES_SYSTEM_PROMPT,
            user=f"帖子内容如下：\n\n{request.content}",
            provider=request.llm_provider,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("生成风格方案失败")
        raise HTTPException(status_code=502, detail=f"生成风格方案失败: {e}")

    raw_styles = data.get("styles") or []
    styles = []
    for i, item in enumerate(raw_styles[:3]):
        try:
            styles.append(
                StyleOption(
                    id=str(item.get("id") or f"style-{i + 1}"),
                    name=str(item.get("name") or f"方案{i + 1}"),
                    vibe=str(item.get("vibe") or ""),
                    layout=str(item.get("layout") or ""),
                )
            )
        except (TypeError, ValueError):
            continue
    if not styles:
        raise HTTPException(status_code=502, detail="文本模型未返回有效的风格方案")
    return StylesResponse(styles=styles)


@router.post("/generate", response_model=GenerateResponse)
async def generate_cards(
    request: GenerateRequest,
    db: AsyncSession = Depends(get_db),
):
    """第三步：LLM 分卡出提示词 → 生图模型逐卡生成 → 落库历史。"""
    style_desc = (
        f"风格名：{request.style.name}\n"
        f"视觉氛围：{request.style.vibe}\n"
        f"版式布局：{request.style.layout}"
    )
    try:
        data = await llm_client.chat_json(
            system=CARDS_SYSTEM_PROMPT,
            user=f"选定的卡片方案：\n{style_desc}\n\n帖子内容：\n\n{request.content}",
            provider=request.llm_provider,
            temperature=0.6,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("生成卡片提示词失败")
        raise HTTPException(status_code=502, detail=f"生成卡片提示词失败: {e}")

    raw_cards = data.get("cards") or []
    if not raw_cards:
        raise HTTPException(status_code=502, detail="文本模型未返回有效的分卡方案")
    if len(raw_cards) > 8:
        raw_cards = raw_cards[:8]  # 防御：异常输出导致的天量分卡

    service = GenerationService(db)

    # 先落 pending 记录，生图成功/失败后各自更新（与图片生成同一约定）
    pending = []  # [(page, prompt, task_id)]
    for item in raw_cards:
        page = int(item.get("page") or (len(pending) + 1))
        prompt = str(item.get("prompt") or "").strip()
        if not prompt:
            continue
        task_id = f"img_{uuid.uuid4().hex[:16]}"
        await service.create_record(
            task_id=task_id,
            model=poster_image.model_name(request.image_provider),
            type="image",
            prompt=prompt,
            image_size=poster_image.BAILIAN_SIZE
            if request.image_provider == "bailian"
            else f"{poster_image.AGNES_SIZE}-{poster_image.AGNES_RATIO}",
        )
        pending.append((page, prompt, task_id))

    if not pending:
        raise HTTPException(status_code=502, detail="分卡结果为空")

    cards = [CardResult(page=p, prompt=t) for p, t, _ in pending]

    # 并发生图（限流），单卡失败不阻断其余卡片
    semaphore = asyncio.Semaphore(IMAGE_CONCURRENCY)

    async def _render(card: CardResult, task_id: str) -> None:
        try:
            async with semaphore:
                result = await poster_image.generate_image(
                    prompt=card.prompt, provider=request.image_provider
                )
            card.image_url = result["url"]
            await service.update_record_status(
                task_id=task_id, status="completed", result_url=card.image_url
            )
            await local_store.save_locally(task_id, card.image_url)
        except Exception as e:
            logger.exception("卡片生图失败: page=%s", card.page)
            card.error = str(e)[:500]
            await service.update_record_status(
                task_id=task_id, status="failed", error_message=card.error
            )

    await asyncio.gather(
        *[_render(card, task_id) for card, (_, _, task_id) in zip(cards, pending)]
    )

    return GenerateResponse(cards=cards)
