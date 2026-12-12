from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from app.config import parse_scopes, settings
from app.db import SessionLocal
from app.models import OAuthState, StravaConnection
from app.services.security import decrypt_value, encrypt_value, hash_state


def build_strava_authorize_url(state: str, redirect_uri: str | None = None) -> str:
    params = {
        "client_id": settings.STRAVA_CLIENT_ID,
        "redirect_uri": redirect_uri or settings.STRAVA_REDIRECT_URI,
        "response_type": "code",
        "scope": ",".join(settings.required_scopes),
        "state": state,
        "approval_prompt": "auto",
    }
    query = "&".join(f"{key}={value}" for key, value in params.items())
    return f"https://www.strava.com/oauth/authorize?{query}"


def persist_oauth_state(browser_session_id: str, state: str) -> None:
    state_digest = hash_state(state)
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=settings.SESSION_TTL_SECONDS)
    with SessionLocal() as session:
        session.add(
            OAuthState(
                state_hash=state_digest,
                browser_session_id=browser_session_id,
                expires_at=expires_at,
            )
        )
        session.commit()


def verify_and_consume_oauth_state(browser_session_id: str | None, state: str | None) -> bool:
    if not browser_session_id or not state:
        return False
    with SessionLocal() as session:
        record = (
            session.query(OAuthState)
            .filter(OAuthState.state_hash == hash_state(state))
            .filter(OAuthState.browser_session_id == browser_session_id)
            .filter(OAuthState.consumed_at.is_(None))
            .filter(OAuthState.expires_at > datetime.now(timezone.utc))
            .first()
        )
        if record is None:
            return False
        record.consumed_at = datetime.now(timezone.utc)
        session.add(record)
        session.commit()
        return True


def exchange_code_for_tokens(code: str, redirect_uri: str | None = None) -> dict[str, Any]:
    response = httpx.post(
        "https://www.strava.com/oauth/token",
        data={
            "client_id": settings.STRAVA_CLIENT_ID,
            "client_secret": settings.STRAVA_CLIENT_SECRET,
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": redirect_uri or settings.STRAVA_REDIRECT_URI,
        },
        timeout=30,
    )
    response.raise_for_status()
    payload = response.json()
    if "access_token" not in payload or "refresh_token" not in payload:
        raise ValueError("Strava token exchange did not include tokens")
    return payload


def normalize_scope_value(scopes: str | list[str] | None) -> list[str]:
    if scopes is None:
        return []
    if isinstance(scopes, list):
        return [scope for value in scopes for scope in parse_scopes(value)]
    return parse_scopes(str(scopes))


def get_connection_for_athlete(athlete_id: int) -> StravaConnection | None:
    with SessionLocal() as session:
        return session.query(StravaConnection).filter(StravaConnection.strava_athlete_id == athlete_id).first()


def upsert_connection(
    athlete_id: int,
    access_token: str,
    refresh_token: str,
    expires_at: datetime,
    scopes: list[str],
) -> str:
    with SessionLocal() as session:
        existing = session.query(StravaConnection).filter(StravaConnection.strava_athlete_id == athlete_id).first()
        if existing is not None:
            existing.access_token_encrypted = encrypt_value(access_token)
            existing.refresh_token_encrypted = encrypt_value(refresh_token)
            existing.expires_at = expires_at
            existing.granted_scopes = scopes
            existing.status = "connected"
            existing.renaming_enabled = True
            existing.disconnected_at = None
            session.add(existing)
            session.commit()
            return existing.id

        connection = StravaConnection(
            strava_athlete_id=athlete_id,
            access_token_encrypted=encrypt_value(access_token),
            refresh_token_encrypted=encrypt_value(refresh_token),
            expires_at=expires_at,
            granted_scopes=scopes,
            status="connected",
            renaming_enabled=True,
        )
        session.add(connection)
        session.commit()
        session.refresh(connection)
        return connection.id


def get_connection_summary(athlete_id: int | None = None) -> dict[str, Any]:
    with SessionLocal() as session:
        query = session.query(StravaConnection)
        if athlete_id is not None:
            query = query.filter(StravaConnection.strava_athlete_id == athlete_id)
        connection = query.order_by(StravaConnection.created_at.desc()).first()
        if connection is None:
            return {"status": "not_connected", "connected": False, "renaming_enabled": False, "scopes": [], "athlete_id": None}
        granted_scopes = normalize_scope_value(connection.granted_scopes)
        missing = [scope for scope in settings.required_scopes if scope not in granted_scopes]
        return {
            "status": connection.status,
            "connected": connection.status == "connected" and not missing,
            "renaming_enabled": connection.renaming_enabled,
            "scopes": granted_scopes,
            "athlete_id": connection.strava_athlete_id,
            "missing_scopes": missing,
        }


def generate_activity_title(activity: dict[str, Any]) -> str:
    name = (activity.get("name") or "Workout").strip() or "Workout"
    sport = (activity.get("sport_type") or activity.get("type") or "Ride").replace("_", " ").title()
    distance_meters = activity.get("distance")
    distance_label = ""
    if isinstance(distance_meters, (int, float)) and distance_meters > 0:
        distance_label = f" · {distance_meters / 1000:.1f} km"
    prefix = f"{sport}: "
    if name.startswith(prefix):
        if not distance_label or name.endswith(distance_label):
            return name
        name = name[len(prefix) :]
    return f"{prefix}{name}{distance_label}"


def decrypt_access_token(connection: StravaConnection) -> str:
    return decrypt_value(connection.access_token_encrypted)


def refresh_connection_if_needed(connection: StravaConnection) -> bool:
    if connection.expires_at > datetime.now(timezone.utc) + timedelta(minutes=5):
        return True
    refresh_token = decrypt_value(connection.refresh_token_encrypted)
    response = httpx.post(
        "https://www.strava.com/oauth/token",
        data={
            "client_id": settings.STRAVA_CLIENT_ID,
            "client_secret": settings.STRAVA_CLIENT_SECRET,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        },
        timeout=30,
    )
    if response.status_code != 200:
        return False
    payload = response.json()
    connection.access_token_encrypted = encrypt_value(payload["access_token"])
    connection.refresh_token_encrypted = encrypt_value(payload.get("refresh_token", refresh_token))
    connection.expires_at = datetime.now(timezone.utc) + timedelta(seconds=int(payload.get("expires_in", 3600)))
    connection.granted_scopes = normalize_scope_value(payload.get("scope"))
    with SessionLocal() as session:
        sess = session.query(StravaConnection).filter(StravaConnection.id == connection.id).first()
        if sess:
            sess.access_token_encrypted = connection.access_token_encrypted
            sess.refresh_token_encrypted = connection.refresh_token_encrypted
            sess.expires_at = connection.expires_at
            sess.granted_scopes = connection.granted_scopes
            session.commit()
    return True
