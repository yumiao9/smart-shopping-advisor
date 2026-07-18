"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    APP_NAME: str = "智购助手 Smart Shopping Advisor"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    SECRET_KEY: str = "change-me-in-production"

    # Database (SQLite for dev, PostgreSQL for production)
    DATABASE_URL: str = "sqlite+aiosqlite:///./smart_shopping.db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # Anthropic (Claude)
    ANTHROPIC_API_KEY: str = ""
    CLAUDE_MODEL: str = "claude-sonnet-5"
    CLAUDE_MAX_TOKENS: int = 4096

    # Scraping
    PLAYWRIGHT_HEADLESS: bool = True
    PROXY_URL: str = ""
    REQUEST_DELAY_MIN: float = 1.0
    REQUEST_DELAY_MAX: float = 3.0

    # Analysis
    MAX_REVIEW_PAGES: int = 10
    MAX_REVIEWS_PER_PAGE: int = 20
    REVIEW_ANALYSIS_BATCH_SIZE: int = 20

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache()
def get_settings() -> Settings:
    return Settings()
