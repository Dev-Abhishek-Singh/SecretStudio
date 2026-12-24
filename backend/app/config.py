"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the Random Secret Generator API."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Random Secret Generator"
    app_version: str = "1.0.0"
    environment: Literal["development", "staging", "production", "test"] = "production"
    debug: bool = False
    log_level: str = "INFO"

    cors_origins: list[str] = Field(default_factory=lambda: ["*"])

    # Reverse proxy / real client IP configuration
    trust_proxy_headers: bool = False
    trusted_proxy_hops: int = Field(default=1, ge=1, le=10)

    # SlowAPI rate limiting
    rate_limit_enabled: bool = True
    rate_limit_default: str = "60/minute"
    rate_limit_generate: str = "30/minute"
    # Use redis://host:port/0 for multi-instance production deployments.
    rate_limit_storage_uri: str = "memory://"

    # Secret generation constraints
    min_secret_length: int = Field(default=12, ge=8, le=64)
    max_secret_length: int = Field(default=512, ge=64, le=4096)
    default_secret_length: int = Field(default=32, ge=12, le=512)
    max_batch_size: int = Field(default=25, ge=1, le=100)


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
