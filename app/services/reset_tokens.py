"""Signed, one-hour, single-use password reset tokens. No database table is needed."""
import hashlib
from datetime import datetime, timedelta, timezone

import jwt

from app.config import settings

RESET_MINUTES = 60


def _key() -> str:
    # A different key from the login token, so a login cookie can never act as a reset token
    return hashlib.sha256((settings.secret_key + "|password-reset").encode()).hexdigest()


def _fingerprint(user) -> str:
    return hashlib.sha256(user.password_hash.encode()).hexdigest()[:16]


def make_reset_token(user, minutes: int = RESET_MINUTES) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.user_id),
        "purpose": "reset",
        "pwf": _fingerprint(user),  # changes when the password changes, so the link works once
        "iat": now,
        "exp": now + timedelta(minutes=minutes),
    }
    return jwt.encode(payload, _key(), algorithm="HS256")


def read_reset_token(token: str) -> dict:
    payload = jwt.decode(token, _key(), algorithms=["HS256"])
    if payload.get("purpose") != "reset":
        raise jwt.InvalidTokenError("not a reset token")
    return payload


def token_matches(user, payload: dict) -> bool:
    return payload.get("pwf") == _fingerprint(user)
