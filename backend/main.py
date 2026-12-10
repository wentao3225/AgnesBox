from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from contextlib import asynccontextmanager
from app.core.config import settings, project_root, data_dir
from app.core.database import init_db
from app.api import api_router
from app.services.agnes_api import agnes_client
from pathlib import Path


def _get_frontend_dir() -> Path:
    """获取前端静态文件目录：优先项目根 frontend/dist，其次 backend/frontend"""
    frontend_dist = project_root / "frontend" / "dist"
    if frontend_dist.exists():
        return frontend_dist
    return project_root / "backend" / "frontend"


frontend_dir = _get_frontend_dir()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await agnes_client.close()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Agnes AI 图片生成平台",
    lifespan=lifespan,
)

# CORS 配置：仅允许本地开发与本机访问
allowed_origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:9000",
    "http://127.0.0.1:9000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": settings.APP_VERSION}


# 本地备份的生成图片（数据目录下 images/），在 SPA catch-all 之前挂载
images_dir = data_dir / "images"
images_dir.mkdir(exist_ok=True)
app.mount("/images", StaticFiles(directory=str(images_dir)), name="images")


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
