import os
from pathlib import Path
from typing import List, Union
from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent

class Settings(BaseSettings):
    PROJECT_NAME: str = "ShopSphere"
    PROJECT_SUBTITLE: str = "Full-Stack E-Commerce Platform"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # Security & JWT
    SECRET_KEY: str = "shopsphere-super-secure-jwt-secret-key-production-ready-32-chars-min"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database
    DATABASE_URL: str = ""
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "shopsphere"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    CACHE_DEFAULT_TIMEOUT: int = 300  # 5 minutes

    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # Email / Notifications
    MAIL_USERNAME: str = ""
    MAIL_PASSWORD: str = ""
    MAIL_FROM: str = "noreply@shopsphere.io"
    MAIL_PORT: int = 587
    MAIL_SERVER: str = "smtp.gmail.com"
    MAIL_FROM_NAME: str = "ShopSphere Support"

    # Payment Gateway Sandbox
    PAYMENT_GATEWAY: str = "SANDBOX"  # SANDBOX, STRIPE, RAZORPAY
    PAYMENT_KEY_ID: str = "test_key_shopsphere_mock"
    PAYMENT_KEY_SECRET: str = "test_secret_shopsphere_mock"

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "https://udmbackend.vercel.app",
    ]

    model_config = SettingsConfigDict(
        env_file=os.path.join(BASE_DIR, ".env"),
        env_ignore_empty=True,
        extra="ignore"
    )

    @property
    def ASYNC_DATABASE_URI(self) -> str:
        env_url = os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL") or self.DATABASE_URL
        if env_url:
            if env_url.startswith("postgres://"):
                env_url = env_url.replace("postgres://", "postgresql+asyncpg://", 1)
            elif env_url.startswith("postgresql+psycopg://"):
                env_url = env_url.replace("postgresql+psycopg://", "postgresql+asyncpg://", 1)
            elif env_url.startswith("postgresql://") and not env_url.startswith("postgresql+"):
                env_url = env_url.replace("postgresql://", "postgresql+asyncpg://", 1)
            return env_url
        if os.getenv("VERCEL") == "1":
            return "sqlite+aiosqlite:////tmp/shopsphere.db"
        return "sqlite+aiosqlite:///./shopsphere.db"

    @property
    def SYNC_DATABASE_URI(self) -> str:
        """Used for Alembic migrations"""
        async_uri = self.ASYNC_DATABASE_URI
        if "postgresql+asyncpg://" in async_uri:
            return async_uri.replace("postgresql+asyncpg://", "postgresql://", 1)
        if "sqlite+aiosqlite:///" in async_uri:
            return async_uri.replace("sqlite+aiosqlite:///", "sqlite:///", 1)
        return async_uri

settings = Settings()
