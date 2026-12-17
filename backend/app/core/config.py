"""Application configuration loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "PhishGuard AI"
    APP_ENV: str = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api"
    LOG_LEVEL: str = "INFO"

    JWT_SECRET_KEY: str = "dev-insecure-change-in-production-64-char-secret-key-00000000"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    RATE_LIMIT_SCAN: str = "30/minute"
    RATE_LIMIT_AUTH: str = "15/minute"
    RATE_LIMIT_DEFAULT: str = "100/minute"

    MONGODB_URI: str = "mongodb://localhost:27017"
    MONGODB_DB_NAME: str = "phishguard_ai"

    ML_MODELS_DIR: str = str(PROJECT_ROOT / "ml" / "saved_models")
    RESEARCH_METRICS_DIR: str = str(PROJECT_ROOT / "research" / "metrics")
    ACTIVE_MODEL_VERSION: str = "hybrid-v1.0.0"

    GOOGLE_SAFE_BROWSING_API_KEY: str = ""
    VIRUSTOTAL_API_KEY: str = ""
    OPENPHISH_FEED_URL: str = "https://openphish.com/feed.txt"
    THREAT_INTEL_CACHE_TTL_SECONDS: int = 3600

    ENABLE_ACTIVE_FETCH_DEFAULT: bool = False
    FETCH_TIMEOUT_SECONDS: float = 5.0
    FETCH_MAX_BYTES: int = 524288
    FETCH_MAX_REDIRECTS: int = 3

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
