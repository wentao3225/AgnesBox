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
    APP_NAME: str = "AgnesBox"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False


settings = Settings()

# SQLite 库固定放在项目根目录，不通过 .env 配置
DATABASE_URL = f"sqlite+aiosqlite:///{project_root / 'agnesbox.db'}"
