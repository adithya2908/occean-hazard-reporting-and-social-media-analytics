from functools import lru_cache
import secrets
from typing import List
from urllib.parse import urlsplit

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ENVIRONMENT: str = "development"
    DATABASE_URL: str = "sqlite:///./ocean_hazard.db"
    JWT_SECRET: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    JWT_EXPIRE_MINUTES: int = 720
    CORS_ORIGINS: str = "http://localhost:8000,http://127.0.0.1:8000"
    RENDER_EXTERNAL_URL: str = ""

    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    MAIL_FROM: str = "noreply@oceanhazard.org"

    APP_BASE_URL: str = "http://localhost:8000"
    LIVE_REFRESH_MINUTES: int = 15

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        if self.RENDER_EXTERNAL_URL:
            parsed = urlsplit(self.RENDER_EXTERNAL_URL)
            if (
                parsed.scheme != "https"
                or not parsed.hostname
                or not parsed.hostname.lower().endswith(".onrender.com")
                or parsed.path not in ("", "/")
                or parsed.username
                or parsed.password
                or parsed.query
                or parsed.fragment
            ):
                raise ValueError("RENDER_EXTERNAL_URL must be an HTTPS Render service URL.")
            origin = f"{parsed.scheme}://{parsed.netloc}"
            if origin not in origins:
                origins.append(origin)
        return origins


@lru_cache
def get_settings() -> Settings:
    return Settings()
