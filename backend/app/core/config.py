from pydantic_settings import BaseSettings
from typing import Optional
import os
from pathlib import Path
from dotenv import load_dotenv

backend_dir = Path(__file__).resolve().parent.parent.parent
config_env = backend_dir.parent / "config" / ".env"
load_dotenv(config_env)

class Settings(BaseSettings):
    AGNES_API_KEY: str = os.getenv("AGNES_API_KEY", "")
    AGNES_API_BASE_URL: str = os.getenv("AGNES_API_BASE_URL", "https://apihub.agnes-ai.com")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./agnesbox.db")
    APP_NAME: str = os.getenv("APP_NAME", "AgnesBox")
    APP_VERSION: str = os.getenv("APP_VERSION", "1.0.0")
    DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"

    class Config:
        env_file_encoding = "utf-8"

settings = Settings()