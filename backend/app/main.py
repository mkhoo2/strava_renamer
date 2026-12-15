from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import text

from app.config import settings
from app.db import Base, SessionLocal, engine
from app.models import ActivityProcessingJob, OAuthState, ProcessedWebhookEvent, StravaConnection
from app.schemas import ConnectionStatusResponse, HealthResponse, StravaSettingsUpdate, WebhookEventEnvelope
from app.services.security import (
    build_browser_session_id,
    build_strava_user_session,
    get_strava_athlete_id_from_session,
    hash_state,
)
from app.services.strava_service import (
    build_strava_authorize_url,
    exchange_code_for_tokens,
    get_connection_summary,
    normalize_scope_value,
    persist_oauth_state,
    upsert_connection,
    verify_and_consume_oauth_state,
)

app = FastAPI(title="Strava Renamer", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_BASE_URL.rstrip("/")],
    allow_methods=["GET"],
    allow_headers=["*"],
    allow_credentials=True,
)
log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
logging.basicConfig(level=log_level)
logger = logging.getLogger(__name__)
logger.setLevel(log_level)


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)


@app.get("/health/live")
def health_live() -> HealthResponse:
    return HealthResponse(status="ok")


@app.get("/health/ready")
def health_ready() -> HealthResponse:
    try:
        with SessionLocal() as session:
            session.execute(text("SELECT 1"))
        return HealthResponse(status="ready", database="ok")
    except Exception:
        return JSONResponse(status_code=503, content={"status": "degraded", "database": "unavailable"})


@app.get("/api/v1/strava/connect")
def connect(request: Request) -> RedirectResponse:
    state = __import__("secrets").token_urlsafe(32)
    browser_session_id = request.cookies.get("strava_oauth_session") or build_browser_session_id()
    persist_oauth_state(browser_session_id, state)
    response = RedirectResponse(build_strava_authorize_url(state), status_code=302)
    response.set_cookie(
        key="strava_oauth_session",
        value=browser_session_id,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=settings.SESSION_TTL_SECONDS,
    )
    return response


@app.get("/api/v1/strava/callback")
def callback(request: Request) -> RedirectResponse:
    error = request.query_params.get("error")
    if error:
        return RedirectResponse(f"{settings.FRONTEND_BASE_URL}/connect/callback?result=denied", status_code=302)

    code = request.query_params.get("code")
    state = request.query_params.get("state")
    browser_session_id = request.cookies.get("strava_oauth_session")
    if not code or not state or not browser_session_id:
        return RedirectResponse(f"{settings.FRONTEND_BASE_URL}/connect/callback?result=invalid_state", status_code=302)

    if not verify_and_consume_oauth_state(browser_session_id, state):
        return RedirectResponse(f"{settings.FRONTEND_BASE_URL}/connect/callback?result=invalid_state", status_code=302)

    try:
        payload = exchange_code_for_tokens(code, settings.STRAVA_REDIRECT_URI)
    except Exception:
        return RedirectResponse(f"{settings.FRONTEND_BASE_URL}/connect/callback?result=backend_error", status_code=302)

    athlete = payload.get("athlete") or {}
    athlete_id = int(athlete.get("id")) if athlete.get("id") is not None else None
    granted_scopes = normalize_scope_value(payload.get("scope"))
    missing_required_scopes = [scope for scope in settings.required_scopes if scope not in granted_scopes]

    if athlete_id is None:
        return RedirectResponse(f"{settings.FRONTEND_BASE_URL}/connect/callback?result=backend_error", status_code=302)

    try:
        expires_at = datetime.now(timezone.utc) + __import__("datetime").timedelta(seconds=int(payload.get("expires_in", 3600)))
        upsert_connection(
            athlete_id=athlete_id,
            access_token=payload["access_token"],
            refresh_token=payload.get("refresh_token", ""),
            expires_at=expires_at,
            scopes=granted_scopes,
        )
    except Exception:
        return RedirectResponse(f"{settings.FRONTEND_BASE_URL}/connect/callback?result=already_linked", status_code=302)

    result = "connected" if not missing_required_scopes else "missing_permissions"
    response = RedirectResponse(f"{settings.FRONTEND_BASE_URL}/connect/callback?result={result}&athlete_id={athlete_id}", status_code=302)
    secure_cookie = settings.STRAVA_REDIRECT_URI.startswith("https://")
    response.set_cookie(
        key="strava_user_session",
        value=build_strava_user_session(athlete_id),
        httponly=True,
        secure=secure_cookie,
        samesite="none" if secure_cookie else "lax",
        max_age=settings.USER_SESSION_TTL_SECONDS,
    )
    response.delete_cookie("strava_oauth_session")
    return response


@app.get("/api/v1/strava/status")
def status(request: Request) -> ConnectionStatusResponse:
    athlete_id = get_strava_athlete_id_from_session(request.cookies.get("strava_user_session"))
    info = get_connection_summary(athlete_id)
    return ConnectionStatusResponse(**info)


@app.patch("/api/v1/strava/settings")
def update_settings(payload: StravaSettingsUpdate) -> ConnectionStatusResponse:
    with SessionLocal() as session:
        connection = None
        if payload.athlete_id is not None:
            connection = session.query(StravaConnection).filter(StravaConnection.strava_athlete_id == payload.athlete_id).first()
        if connection is None:
            connection = session.query(StravaConnection).order_by(StravaConnection.created_at.desc()).first()
        if connection is None:
            raise HTTPException(status_code=404, detail="No connection found")
        if payload.renaming_enabled is not None:
            connection.renaming_enabled = payload.renaming_enabled
        if payload.status is not None:
            connection.status = payload.status
        if payload.status == "deauthorized":
            connection.disconnected_at = datetime.now(timezone.utc)
        session.commit()
    info = get_connection_summary(connection.strava_athlete_id)
    return ConnectionStatusResponse(**info)


@app.delete("/api/v1/strava/connection")
def disconnect(athlete_id: int | None = None) -> dict[str, str]:
    with SessionLocal() as session:
        connection = None
        if athlete_id is not None:
            connection = session.query(StravaConnection).filter(StravaConnection.strava_athlete_id == athlete_id).first()
        else:
            connection = session.query(StravaConnection).order_by(StravaConnection.created_at.desc()).first()
        if connection is None:
            raise HTTPException(status_code=404, detail="No connection found")
        connection.status = "deauthorized"
        connection.renaming_enabled = False
        connection.disconnected_at = datetime.now(timezone.utc)
        session.commit()
    return {"status": "disconnected"}


@app.get("/webhooks/strava")
def strava_webhook_challenge(request: Request) -> dict[str, str]:
    challenge = request.query_params.get("hub.challenge")
    if not challenge:
        logger.warning("Rejected Strava webhook validation request without hub.challenge")
        raise HTTPException(status_code=400, detail="Missing webhook challenge")
    logger.info(
        "Received Strava webhook validation request: mode=%s verify_token_present=%s",
        request.query_params.get("hub.mode"),
        request.query_params.get("hub.verify_token") is not None,
    )
    return {"hub.challenge": challenge}


@app.post("/webhooks/strava")
def handle_strava_webhook(payload: dict[str, Any]) -> dict[str, str]:
    event_type = payload.get("object_type") or payload.get("type")
    aspect_type = payload.get("aspect_type")
    event_id = payload.get("id")
    subscription_id = payload.get("subscription_id")
    logger.info(
        "Received Strava webhook: event_id=%s subscription_id=%s object_type=%s aspect_type=%s",
        event_id,
        subscription_id,
        event_type,
        aspect_type,
    )
    if event_type != "activity" or aspect_type != "create":
        logger.info(
            "Ignoring Strava webhook: event_id=%s object_type=%s aspect_type=%s",
            event_id,
            event_type,
            aspect_type,
        )
        return {"status": "ignored"}

    owner_id = payload.get("owner_id") or (payload.get("owner", {}) or {}).get("id")
    object_id = payload.get("object_id") or (payload.get("object", {}) or {}).get("id")
    if owner_id is None or object_id is None:
        logger.warning(
            "Rejecting Strava activity-create webhook with missing identity: event_id=%s has_owner_id=%s has_object_id=%s",
            event_id,
            owner_id is not None,
            object_id is not None,
        )
        raise HTTPException(status_code=400, detail="Missing Strava webhook identity fields")

    source_event_id = str(
        payload.get("id")
        or f"{payload.get('subscription_id', '')}:{owner_id}:{object_id}:{aspect_type}:{payload.get('event_time', '')}"
    )
    try:
        with SessionLocal() as session:
            existing = (
                session.query(ProcessedWebhookEvent)
                .filter(ProcessedWebhookEvent.source_event_id == source_event_id)
                .filter(ProcessedWebhookEvent.event_type == event_type)
                .first()
            )
            if existing is not None:
                logger.info(
                    "Acknowledging duplicate Strava webhook: event_id=%s source_event_id=%s",
                    event_id,
                    source_event_id,
                )
                return {"status": "accepted"}

            connection = session.query(StravaConnection).filter(
                StravaConnection.strava_athlete_id == int(owner_id)
            ).first()
            if connection is None:
                logger.warning(
                    "No Strava connection found for activity-create webhook: event_id=%s athlete_id=%s; queueing without connection",
                    event_id,
                    owner_id,
                )

            session.add(
                ProcessedWebhookEvent(
                    source_event_id=source_event_id,
                    event_type=event_type,
                    athlete_id=int(owner_id),
                    payload=payload,
                    processed_at=datetime.now(timezone.utc),
                )
            )
            session.flush()

            job = ActivityProcessingJob(
                strava_connection_id=connection.id if connection else None,
                strava_athlete_id=int(owner_id),
                strava_activity_id=int(object_id),
                event_type=event_type,
                event_metadata={"payload": payload},
                status="queued",
                next_attempt_at=datetime.now(timezone.utc),
            )
            session.add(job)
            session.commit()
            logger.info(
                "Queued Strava activity job: event_id=%s source_event_id=%s athlete_id=%s activity_id=%s job_id=%s connection_found=%s",
                event_id,
                source_event_id,
                owner_id,
                object_id,
                job.id,
                connection is not None,
            )
    except Exception:
        logger.exception(
            "Failed to persist Strava activity-create webhook: event_id=%s source_event_id=%s athlete_id=%s activity_id=%s",
            event_id,
            source_event_id,
            owner_id,
            object_id,
        )
        raise
    return {"status": "accepted"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
