from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]
BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(ROOT_DIR / ".env"), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Crop to Cash"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    JWT_SECRET_KEY: str = "dev-only-insecure-secret-change-in-production-crop-to-cash-2026"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 14

    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:8080,http://localhost:8000,http://127.0.0.1:8080"

    DATABASE_URL: str = f"sqlite:///{(BACKEND_DIR / 'crop_to_cash_dev.db').as_posix()}"

    STORAGE_BACKEND: str = "local"
    LOCAL_UPLOAD_DIR: str = str(BACKEND_DIR / "uploads")
    S3_ENDPOINT_URL: str = "http://localhost:9000"
    S3_ACCESS_KEY: str = "minioadmin"
    S3_SECRET_KEY: str = "minioadmin"
    S3_BUCKET_NAME: str = "crop-to-cash-media"
    S3_REGION: str = "ap-south-1"

    OTP_PROVIDER: str = "dev_simulator"
    OTP_EXPIRY_SECONDS: int = 300
    OTP_MAX_ATTEMPTS: int = 5
    FIREBASE_PROJECT_ID: str = ""
    FIREBASE_CREDENTIALS_PATH: str = ""

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    RAZORPAY_KEY_ID: str = ""
    RAZORPAY_KEY_SECRET: str = ""
    RAZORPAY_WEBHOOK_SECRET: str = ""

    FCM_SERVER_KEY: str = ""

    BOOTSTRAP_ADMIN_PHONE: str = "+919000000001"
    BOOTSTRAP_ADMIN_SECRET: str = ""

    MAX_UPLOAD_BYTES: int = Field(default=5 * 1024 * 1024)

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def is_development(self) -> bool:
        return self.APP_ENV.lower() in {"development", "dev", "test", "testing"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
