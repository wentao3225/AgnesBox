import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv
from app.core.paths import get_project_root

project_root = get_project_root()


def _load_env():
    """加载 .env 文件（override=True：.env 为准，避免过期的系统环境变量劫持 API Key）"""
    env_paths = [
        project_root / "config" / ".env",
        project_root / "backend" / "config" / ".env",
    ]
    for env_path in env_paths:
        if env_path.exists():
            load_dotenv(env_path, override=True)
            return env_path
    return None


_load_env()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file_encoding="utf-8")

    AGNES_API_KEY: str = ""
    AGNES_API_BASE_URL: str = "https://api.agnes-ai.cn"

    # 星辰 TeleAI（天翼 AI 开放平台）。APP_ID 用于公网调用的 X-APP-ID 头
    TELEAI_API_KEY: str = ""
    TELEAI_APP_ID: str = ""
    TELEAI_API_BASE_URL: str = "https://api-maas.teleai.com.cn"
    # 星辰免费额度总量（官方无额度查询 API，本地台账用：总量 - 本系统成功消耗）。
    # 资源包额度变化时改这里。
    TELEAI_IMAGE_QUOTA_TOTAL: int = 1000
    TELEAI_VIDEO_QUOTA_TOTAL: int = 1200

    APP_NAME: str = "AgnesBox"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # 数据目录（SQLite 数据库与图片备份）。部署时可设 AGNESBOX_DATA_DIR 指向挂载卷
    DATA_DIR: str = ""


settings = Settings()


def _resolve_data_dir() -> Path:
    # 注意：pydantic 字段名是 DATA_DIR，不会自动读 AGNESBOX_DATA_DIR 环境变量，
    # 必须显式读取，否则容器里会回退到项目根目录（数据不落卷、重建即丢）。
    raw = (os.environ.get("AGNESBOX_DATA_DIR") or settings.DATA_DIR or "").strip()
    return Path(raw).expanduser().resolve() if raw else project_root


data_dir = _resolve_data_dir()

DATABASE_URL = f"sqlite+aiosqlite:///{(data_dir / 'agnesbox.db').as_posix()}"
