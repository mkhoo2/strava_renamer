from __future__ import annotations

import base64
import hashlib
import secrets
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


def strip_sensitive(value: Any) -> str:
    return "[redacted]" if value is not None else ""
