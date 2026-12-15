from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import time
from typing import Any

from cryptography.fernet import Fernet

from app.config import settings


def _fernet_key() -> bytes:
    secret = settings.TOKEN_ENCRYPTION_KEY or "strava-renamer-local-dev-secret"
    digest = hashlib.sha256(secret.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def encrypt_value(value: str) -> str:
    return Fernet(_fernet_key()).encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_value(value: str) -> str:
    return Fernet(_fernet_key()).decrypt(value.encode("utf-8")).decode("utf-8")


def hash_state(state: str) -> str:
    return hashlib.sha256(state.encode("utf-8")).hexdigest()


def build_browser_session_id() -> str:
    return secrets.token_urlsafe(32)


def build_strava_user_session(athlete_id: int) -> str:
    expires_at = int(time.time()) + settings.USER_SESSION_TTL_SECONDS
    payload = f"{athlete_id}.{expires_at}"
    signing_key = hashlib.sha256(
        f"strava-renamer-user-session:{settings.TOKEN_ENCRYPTION_KEY}".encode("utf-8")
    ).digest()
    signature = hmac.new(signing_key, payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}.{signature}"


def get_strava_athlete_id_from_session(token: str | None) -> int | None:
    if not token:
        return None

    try:
        athlete_id_text, expires_at_text, signature = token.split(".", 2)
        athlete_id = int(athlete_id_text)
        expires_at = int(expires_at_text)
    except ValueError:
        return None

    payload = f"{athlete_id}.{expires_at}"
    signing_key = hashlib.sha256(
        f"strava-renamer-user-session:{settings.TOKEN_ENCRYPTION_KEY}".encode("utf-8")
    ).digest()
    expected_signature = hmac.new(signing_key, payload.encode("utf-8"), hashlib.sha256).hexdigest()
    if (
        athlete_id <= 0
        or expires_at <= int(time.time())
        or not hmac.compare_digest(signature, expected_signature)
    ):
        return None

    return athlete_id


def strip_sensitive(value: Any) -> str:
    return "[redacted]" if value is not None else ""
