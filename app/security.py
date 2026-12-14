from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.config import settings

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    """Turn a password into a bcrypt hash (cost factor 12, as in the SRS)."""
    raw = password.encode("utf-8")[:72]  # bcrypt only uses the first 72 bytes
    return bcrypt.hashpw(raw, bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Check a password against a stored hash."""
    raw = password.encode("utf-8")[:72]
    return bcrypt.checkpw(raw, password_hash.encode("utf-8"))


def create_access_token(user_id: str, role: str) -> str:
    """Create a signed JWT that expires after JWT_EXPIRE_HOURS (24 h)."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "role": role,
        "iat": now,
        "exp": now + timedelta(hours=settings.jwt_expire_hours),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    """Read a JWT. Raises an error if it is expired or has been changed."""
    return jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])