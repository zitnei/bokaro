"""Application configuration loaded from environment."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_NAME: str = "Vocaloid AI MV"
    ENV: str = "local"
    DEBUG: bool = True

    # Auth
    JWT_SECRET: str = "change-me-in-production-please"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MIN: int = 1440  # 24h

    # DB
    DATABASE_URL: str = f"sqlite:///{BASE_DIR / 'storage' / 'dev.db'}"

    # Redis / Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # Storage
    STORAGE_DIR: str = str(BASE_DIR / "storage")
    MAX_UPLOAD_MB: int = 30

    # CORS
    ALLOWED_ORIGINS: List[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )
    # When True, also allow Vercel preview URLs (https://*.vercel.app) via regex.
    ALLOW_VERCEL_PREVIEWS: bool = True

    # Stripe (optional)
    STRIPE_SECRET_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""

    # Object storage (S3 / Cloudflare R2 / Backblaze B2 / MinIO).
    # When S3_BUCKET is set, audio uploads + rendered MP4s live there instead of
    # local disk. Leave empty to keep using STORAGE_DIR on local filesystem.
    S3_ENDPOINT_URL: str = ""           # e.g. https://abc.r2.cloudflarestorage.com
    S3_BUCKET: str = ""
    S3_ACCESS_KEY: str = ""
    S3_SECRET_KEY: str = ""
    S3_REGION: str = "auto"             # "auto" works for R2/B2; use real region for AWS
    S3_PUBLIC_BASE_URL: str = ""        # public CDN URL prefix (optional)

    # Rate limits (per-IP, in-memory by default)
    RATE_LIMIT_AUTH: str = "30/minute"
    RATE_LIMIT_WRITE: str = "60/minute"
    RATE_LIMIT_READ: str = "300/minute"

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def split_origins(cls, v):
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v

    @property
    def s3_enabled(self) -> bool:
        return bool(self.S3_BUCKET and self.S3_ACCESS_KEY and self.S3_SECRET_KEY)

    @property
    def storage_path(self) -> Path:
        p = Path(self.STORAGE_DIR)
        p.mkdir(parents=True, exist_ok=True)
        (p / "audio").mkdir(exist_ok=True)
        (p / "output").mkdir(exist_ok=True)
        (p / "temp").mkdir(exist_ok=True)
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
