from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
from dotenv import load_dotenv

backend_dir = Path(__file__).resolve().parent.parent.parent
config_env = backend_dir.parent / "config" / ".env"
load_dotenv(config_env)

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file_encoding="utf-8")

    AGNES_API_KEY: str = ""
    AGNES_API_BASE_URL: str = "https://apihub.agnes-ai.com"
    DATABASE_URL: str = f"sqlite+aiosqlite:///{backend_dir.parent / 'agnesbox.db'}"
    APP_NAME: str = "AgnesBox"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

settings = Settings()
