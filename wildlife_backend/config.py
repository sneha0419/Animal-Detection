"""
WILDLIFE AI DRONE BACKEND - Application Configuration
"""
import os
import tempfile
from pydantic_settings import BaseSettings, SettingsConfigDict

env_file_path = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_file_path):
    try:
        from dotenv import load_dotenv
        load_dotenv(env_file_path)
    except ImportError:
        pass

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=env_file_path, env_file_encoding="utf-8", extra="ignore")

    PROJECT_NAME: str = "WILDLIFE AI DRONE - Backend Service"
    PROJECT_VERSION: str = "1.0.0"
    API_PREFIX: str = "/api"
    
    # Secret Key for JWT Signing
    JWT_SECRET: str = "WILDLIFE_AI_DRONE_SUPER_SECRET_JWT_KEY_2026"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # Internal Service Token for AI Pipeline ingestion
    SERVICE_AUTH_TOKEN: str = "AI_PIPELINE_SECRET_TOKEN_998877"
    
    # Runtime Environment
    IS_VERCEL: bool = bool(os.environ.get("VERCEL"))

    # SQLite Database File (use system temp dir /tmp on Vercel read-only serverless filesystem)
    DATABASE_FILE: str = (
        os.path.join(tempfile.gettempdir(), "wildlife_drone.db")
        if os.environ.get("VERCEL")
        else os.path.join(os.path.dirname(__file__), "wildlife_drone.db")
    )

    # Media Storage
    MEDIA_DIR: str = (
        os.path.join(tempfile.gettempdir(), "media")
        if os.environ.get("VERCEL")
        else os.path.join(os.path.dirname(__file__), "media")
    )
    THUMBNAIL_DIR: str = (
        os.path.join(tempfile.gettempdir(), "media", "thumbnails")
        if os.environ.get("VERCEL")
        else os.path.join(os.path.dirname(__file__), "media", "thumbnails")
    )

    # Cloudinary Credentials
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""

settings = Settings()

