import uuid
from datetime import timedelta

import jwt
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.activity_log import ActivityLog
from app.models.user import utcnow
from app.repositories.user_repository import UserRepository
from app.security import hash_password
from app.services import email_service
from app.services.activity_log_service import record_event
from app.services.reset_tokens import make_reset_token, read_reset_token, token_matches

router = APIRouter(tags=["password-reset"])

MAX_RESET_EMAILS_PER_HOUR = 3
GENERIC = (
    "If that email is registered, we have sent a reset link. "
    "Please check your inbox and your spam folder."
)
BAD_LINK = "This reset link is invalid or has expired. Please ask for a new one."


class ForgotRequest(BaseModel):
    email: EmailStr


class ResetRequest(BaseModel):
    token: str = Field(min_length=1, max_length=2000)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def needs_a_number(cls, value: str) -> str:
        if not any(ch.isdigit() for ch in value):
            raise ValueError("Password must contain at least one number")
        return value


def _base_url(request: Request) -> str:
    base = settings.app_base_url.strip().rstrip("/") or str(request.base_url).rstrip("/")
    if settings.app_env == "production" and base.startswith("http://"):
        base = "https://" + base[len("http://"):]
    return base


@router.post("/auth/forgot")
def forgot(
    data: ForgotRequest,
    request: Request,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """FR-9: email a one-hour reset link. The answer is the same whether or not the email exists."""
    user = UserRepository(db).get_by_email(data.email)
    if user and user.is_active and user.is_verified and user.role != "demo":
        hour_ago = utcnow() - timedelta(hours=1)
        recent = db.scalar(
            select(func.count())
            .select_from(ActivityLog)
            .where(
                ActivityLog.user_id == user.user_id,
                ActivityLog.event_type == "reset_requested",
                ActivityLog.created_at >= hour_ago,
            )
        ) or 0
        if recent < MAX_RESET_EMAILS_PER_HOUR:
            record_event(db, user.user_id, "reset_requested", "Password reset link requested")
            link = f"{_base_url(request)}/reset-password?token={make_reset_token(user)}"
            background.add_task(email_service.send_reset_email, user.email, link)
    return {"message": GENERIC}


@router.post("/auth/reset")
def reset(data: ResetRequest, db: Session = Depends(get_db)):
    """FR-9: choose a new password with the emailed link (works once, for one hour)."""
    try:
        payload = read_reset_token(data.token)
        user_id = uuid.UUID(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status_code=400, detail=BAD_LINK)
    repo = UserRepository(db)
    user = repo.get_by_id(user_id)
    if user is None or not user.is_active or user.role == "demo" or not token_matches(user, payload):
        raise HTTPException(status_code=400, detail=BAD_LINK)
    user.password_hash = hash_password(data.new_password)
    user.failed_attempts = 0
    user.locked_until = None
    repo.save(user)
    record_event(db, user.user_id, "password_reset", "Password reset with an emailed link")
    return {"message": "Your password has been changed. You can log in now."}
