from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
from dotenv import load_dotenv
import sys


def _get_project_root() -> Path:
    """获取项目根目录：打包后为 exe 所在目录，开发时为 AgnesBox/"""
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).parent
    # backend/app/core/config.py -> project_root
    return Path(__file__).resolve().parent.parent.parent.parent


project_root = _get_project_root()


def _load_env():
    """加载 .env 文件"""
    env_paths = [
        project_root / "config" / ".env",
        project_root / "backend" / "config" / ".env",
    ]
    for env_path in env_paths:
        if env_path.exists():
            load_dotenv(env_path)
            return env_path
    return None


_load_env()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file_encoding="utf-8")

    AGNES_API_KEY: str = ""
    AGNES_API_BASE_URL: str = "https://apihub.agnes-ai.com"
    DATABASE_URL: str = ""
    APP_NAME: str = "AgnesBox"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    def model_post_init(self, __context):
        # 始终使用绝对路径，忽略 .env 中的 DATABASE_URL
        db_path = project_root / "agnesbox.db"
        object.__setattr__(self, 'DATABASE_URL', f"sqlite+aiosqlite:///{db_path}")


settings = Settings()
