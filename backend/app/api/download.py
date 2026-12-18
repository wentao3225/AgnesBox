"""云端图片/视频的下载代理。

浏览器无法直接 fetch Agnes 图床（跨域无 CORS 头），前端 download 属性也会被跨域忽略。
这里由后端代为下载，再以同源附件形式返回，前端 <a download> 即可直接保存。

注意：这是本地自用工具，仅允许 http(s)，不限制域名；公网部署时请加域名白名单防 SSRF。
"""
import mimetypes
from pathlib import Path
from urllib.parse import quote, urlparse

import httpx
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

router = APIRouter()


def _sniff_ext(content: bytes) -> str:
    """按文件头判断类型，兜底图床不返回 content-type 的情况（如 .bin 问题）。"""
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if content.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return ".webp"
    if content[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    if content[4:8] == b"ftyp":
        return ".mp4"
    return ""


@router.get("")
async def proxy_download(
    url: str = Query(..., description="要下载的公网资源 URL"),
    filename: str = Query(None, description="保存文件名（可省略扩展名）"),
):
    if not url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="仅支持 http(s) 资源")

    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(60.0, connect=10.0), follow_redirects=True
        ) as client:
            resp = await client.get(url)
            resp.raise_for_status()
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"代理下载失败: {e}")

    media_type = resp.headers.get("content-type", "application/octet-stream").split(";")[0].strip()

    name = filename
    if not name:
        name = urlparse(url).path.split("/")[-1] or "download"
    if "." not in name:
        # 扩展名依次尝试：文件魔数（最准）→ content-type → URL 路径
        ext = _sniff_ext(resp.content)
        if not ext and media_type and media_type != "application/octet-stream":
            ext = mimetypes.guess_extension(media_type) or ""
        if not ext:
            ext = Path(urlparse(url).path).suffix.lower()
        name += ext or ".bin"

    return Response(
        content=resp.content,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(name)}"},
    )
