from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


def parse_scopes(value: str) -> list[str]:
    return value.replace(",", " ").split()


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./strava_renamer.db"
    STRAVA_CLIENT_ID: str = "replace_me"
    STRAVA_CLIENT_SECRET: str = "replace_me"
    STRAVA_REDIRECT_URI: str = "http://localhost:8000/api/v1/strava/callback"
    STRAVA_SCOPES: str = "activity:read,activity:write read"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    FRONTEND_BASE_URL: str = "http://localhost:3000"
    TOKEN_ENCRYPTION_KEY: str = "development-secret-key"
    SESSION_TTL_SECONDS: int = 600
    USER_SESSION_TTL_SECONDS: int = 2_592_000
    LOG_LEVEL: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @property
    def required_scopes(self) -> List[str]:
        return parse_scopes(self.STRAVA_SCOPES)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
