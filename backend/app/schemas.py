from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class OAuthStartResponse(BaseModel):
    redirect_url: str


class ConnectionStatusResponse(BaseModel):
    status: str
    connected: bool
    renaming_enabled: bool
    scopes: list[str] = Field(default_factory=list)
    athlete_id: int | None = None
    missing_scopes: list[str] = Field(default_factory=list)


class StravaSettingsUpdate(BaseModel):
    athlete_id: int | None = None
    renaming_enabled: bool | None = None
    status: Literal["connected", "reconnect-required", "deauthorized", "disconnected"] | None = None


class WebhookEventEnvelope(BaseModel):
    object_type: str | None = None
    object_id: int | None = None
    owner_id: int | None = None
    aspect_type: str | None = None
    subscription_id: int | None = None
    event_time: int | None = None
    updates: dict[str, Any] = Field(default_factory=dict)
    id: str | None = None


class HealthResponse(BaseModel):
    status: str
    database: str | None = None
    message: str | None = None
