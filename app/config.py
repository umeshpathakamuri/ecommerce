from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

import os

_base_config = SettingsConfigDict(
    env_file=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env"),
    env_ignore_empty=True,
    extra="ignore",
)

class AppSettings(BaseSettings):
    APP_NAME: str = "FastShip"
    _APP_DOMAIN: str = "udmbackend.vercel.app"

    @property
    def APP_DOMAIN(self) -> str:
        domain = os.getenv("APP_DOMAIN") or os.getenv("VERCEL_PROJECT_PRODUCTION_URL") or os.getenv("VERCEL_URL")
        if domain:
            # Strip any leading protocol if passed
            domain = domain.replace("https://", "").replace("http://", "").strip("/")
            return domain
        return self._APP_DOMAIN
class DatabaseSettings(BaseSettings):
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = ""
    POSTGRES_DB: str = "fastship"
    # Use "sqlite" to fallback to SQLite when PostgreSQL isn't available
    DATABASE_URL: str | None = None
    
    model_config = _base_config

    @property
    def DATABASE_URI(self) -> str:
        """Return the database URL to use.
        
        If DATABASE_URL or POSTGRES_URL is set in environment, use it directly.
        Otherwise fallback to SQLite database so serverless deployments without
        PostgreSQL configured run smoothly.
        """
        env_url = os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL") or os.getenv("POSTGRES_PRISMA_URL") or self.DATABASE_URL
        if env_url:
            if env_url.startswith("postgres://"):
                env_url = env_url.replace("postgres://", "postgresql+asyncpg://", 1)
            elif env_url.startswith("postgresql+psycopg://"):
                env_url = env_url.replace("postgresql+psycopg://", "postgresql+asyncpg://", 1)
            elif env_url.startswith("postgresql://") and not env_url.startswith("postgresql+"):
                env_url = env_url.replace("postgresql://", "postgresql+asyncpg://", 1)
            return env_url
        if os.getenv("VERCEL") == "1":
            return "sqlite+aiosqlite:////tmp/fastship.db"
        return "sqlite+aiosqlite:///./fastship.db"
    @property
    def POSTGRES_URL(self):
        return f"postgresql+asyncpg://{self.POSTGRES_USER}"



class SecuritySettings(BaseSettings):
    # Provide safe defaults for local development; override via .env in production
    JWT_SECRET: str = "very-strong-secret-key-that-is-at-least-32-bytes-long"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 20  # 20 minutes default

    model_config = _base_config
    
class NotificationSettings(BaseSettings):
    
    MAIL_USERNAME: str = ""
    MAIL_PASSWORD: str = ""
    MAIL_FROM: str = ""
    MAIL_PORT: int = 587
    MAIL_SERVER: str = ""
    MAIL_FROM_NAME: str = "FastShip"
    MAIL_STARTTLS: bool = True
    MAIL_SSL_TLS: bool = False
    USE_CREDENTIALS: bool = True
    VALIDATE_CERTS: bool = False
    
    TWILIO_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_NUMBER: str = ""
    
    model_config = _base_config
    

settings = DatabaseSettings()

db_settings = settings
notification_settings = NotificationSettings()

security_settings = SecuritySettings()
app_settings = AppSettings()