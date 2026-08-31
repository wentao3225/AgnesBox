from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from contextlib import asynccontextmanager
from app.core.config import settings, project_root
from app.core.database import init_db
from app.api import api_router
from app.services.agnes_api import agnes_client
from pathlib import Path
import sys
import os


def _get_frontend_dir() -> Path:
    """获取前端静态文件目录"""
    if getattr(sys, 'frozen', False):
        # 打包后：exe 同级目录/_internal/frontend
        internal_dir = project_root / "_internal"
        if internal_dir.exists():
            return internal_dir / "frontend"
        return project_root / "frontend"
    # 开发时：项目根目录/frontend/dist
    return project_root / "frontend" / "dist"


frontend_dir = _get_frontend_dir()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await agnes_client.close()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Agnes AI 图片和视频生成平台",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": settings.APP_VERSION}


# 挂载前端静态文件
if frontend_dir.exists():
    static_dir = frontend_dir / "assets"
    if static_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(static_dir)), name="static-assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        if full_path.startswith("api/") or full_path == "health":
            return JSONResponse({"error": "Not Found"}, status_code=404)

        file_path = frontend_dir / full_path
        if file_path.exists() and file_path.is_file():
            return FileResponse(str(file_path))

        index_html = frontend_dir / "index.html"
        if index_html.exists():
            return FileResponse(str(index_html))

        return JSONResponse({"error": "Not Found"}, status_code=404)
