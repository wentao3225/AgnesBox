"""生成图片的本地备份。

生成成功后把图片下载到项目根 images/{task_id}.{ext}，云端 URL 仍原样保存在
result_url（平台侧 URL 可能过期，本地副本用于兜底）。历史记录接口展示时用
resolve() 优先返回 /images/... 本地路径，本地没有再回退云端 URL。

下载/写盘失败只记 warning，绝不影响生成主流程。
"""
import base64
import logging
import mimetypes
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import httpx

from app.core.config import data_dir

logger = logging.getLogger(__name__)

IMAGES_DIR = data_dir / "images"

_SAFE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


def build_local_index() -> dict:
    """一次性扫描 images 目录，返回 {task_id: 文件名}，供列表批量解析本地备份。

    避免逐条 glob（记录数 × 目录文件数的重复扫描，目录大时会明显拖慢列表接口）。
    """
    try:
        return {f.stem: f.name for f in IMAGES_DIR.iterdir() if f.is_file()}
    except OSError:
        return {}


def resolve(task_id: str, remote_url: Optional[str]) -> Optional[str]:
    """历史记录展示用：本地有备份则返回 /images/xxx，否则原样返回云端 URL。"""
    if not remote_url or not task_id:
        return remote_url
    try:
        for f in IMAGES_DIR.glob(f"{task_id}.*"):
            if f.is_file():
                return f"/images/{f.name}"
    except OSError:
        pass
    return remote_url


async def save_locally(task_id: str, url: str) -> Optional[Path]:
    """下载（或解码 data URI）图片到 images/ 目录；失败返回 None。"""
    try:
        IMAGES_DIR.mkdir(parents=True, exist_ok=True)

        if url.startswith("data:"):
            # data:image/png;base64,xxxx
            header, _, b64 = url.partition(",")
            ext = ".jpg" if "jpeg" in header or "jpg" in header else ".png"
            data = base64.b64decode(b64)
        else:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(60.0, connect=10.0), follow_redirects=True
            ) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                data = resp.content
                content_type = resp.headers.get("content-type", "")

            path_ext = Path(urlparse(url).path).suffix.lower()
            if path_ext in _SAFE_EXTS:
                ext = path_ext
            else:
                guessed = mimetypes.guess_extension(content_type.split(";")[0].strip())
                ext = guessed if guessed in _SAFE_EXTS else ".png"

        path = IMAGES_DIR / f"{task_id}{ext}"
        path.write_bytes(data)
        logger.info("图片已本地备份: %s (%d bytes)", path.name, len(data))
        return path
    except Exception:
        logger.warning("图片本地备份失败 task_id=%s", task_id, exc_info=True)
        return None
