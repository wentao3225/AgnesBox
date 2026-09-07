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
    
    # Railway 部署：前端构建在项目根目录/frontend/dist
    frontend_dist = project_root / "frontend" / "dist"
    if frontend_dist.exists():
        return frontend_dist
    
    # 其他情况：尝试 backend/frontend（打包脚本创建的目录）
    backend_frontend = project_root / "backend" / "frontend"
    if backend_frontend.exists():
        return backend_frontend
    
    # 默认：项目根目录/frontend/dist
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

# CORS 配置：支持开发和 Railway 部署
allowed_origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:9000",
    "http://127.0.0.1:9000",
]

# Railway 部署时添加动态域名
railway_url = os.environ.get("RAILWAY_PUBLIC_URL")
if railway_url:
    allowed_origins.append(railway_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=r"https?://.*\.(railway\.app|vercel\.app)$",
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

        try:
            file_path = (frontend_dir / full_path).resolve()
        except OSError:
            return JSONResponse({"error": "Not Found"}, status_code=404)

        # 阻断 ../、盘符等穿越到 frontend 目录之外的请求
        if not file_path.is_relative_to(frontend_dir.resolve()):
            return JSONResponse({"error": "Not Found"}, status_code=404)

        if file_path.is_file():
            return FileResponse(str(file_path))

        index_html = frontend_dir / "index.html"
        if index_html.exists():
            return FileResponse(str(index_html))

        return JSONResponse({"error": "Not Found"}, status_code=404)
