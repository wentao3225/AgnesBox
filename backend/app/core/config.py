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

    # ---- 帖子卡片功能：文本模型（小米 / Agnes 二选一）----
    XIAOMI_API_KEY: str = ""
    XIAOMI_BASE_URL: str = "https://api.xiaomimimo.com/v1"  # 含 /v1，注意与 Agnes 不同
    XIAOMI_LLM_MODEL: str = "mimo-v2-flash"
    POSTER_LLM_MODEL_AGNES: str = "agnes-2.5-flash"

    # ---- 帖子卡片功能：生图模型（百炼 / Agnes 二选一）----
    BAILIAN_API_KEY: str = ""
    BAILIAN_BASE_URL: str = "https://dashscope.aliyuncs.com/api/v1"  # DashScope 根路径，不带 /v1
    BAILIAN_IMAGE_MODEL: str = "wan2.2-t2i-flash"
    POSTER_IMAGE_MODEL_AGNES: str = "agnes-image-2.5-flash"


settings = Settings()

# SQLite 库固定放在项目根目录，不通过 .env 配置
DATABASE_URL = f"sqlite+aiosqlite:///{project_root / 'agnesbox.db'}"
