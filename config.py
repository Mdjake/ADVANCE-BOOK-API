"""
Configuration settings for BookVault API.
Uses environment variables with sensible defaults.
"""

from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # API
    API_TITLE: str = "BookVault API"
    API_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # CORS - allow all by default; restrict in production
    ALLOWED_ORIGINS: List[str] = ["*"]

    # Rate limiting
    RATE_LIMIT: int = 30  # requests per minute per IP

    # Libgen
    LIBGEN_MIRROR: str = "li"          # li, bz, gs, etc.
    DEFAULT_RESULTS: int = 25
    MAX_RESULTS: int = 100

    # Cache (simple in-memory TTL in seconds)
    CACHE_TTL: int = 300               # 5 minutes

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
