import os
import secrets
import shutil
import uuid
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.user import User, utcnow
from app.repositories.upload_repository import UploadRepository
from app.repositories.user_repository import UserRepository
from app.routers.profile import _delete_everything
from app.security import create_access_token, hash_password
from app.services.activity_log_service import record_event
from app.services.upload_processor import process_upload

router = APIRouter(prefix="/demo", tags=["demo"])

SAMPLE_FILE = Path(__file__).resolve().parent.parent / "sample" / "demo_sales.csv"
DEMO_LIFETIME = timedelta(hours=1)
MAX_DEMO_ACCOUNTS = 20


def _remove_files(paths: list[str]) -> None:
    for path in paths:
        try:
            os.remove(path)
        except OSError:
            pass


def _remove_expired(db: Session) -> None:
    """Delete demo accounts older than DEMO_LIFETIME, with all their data."""
    cutoff = utcnow() - DEMO_LIFETIME
    old = list(db.scalars(select(User).where(User.role == "demo", User.created_at < cutoff)))
    for user in old:
        try:
            _remove_files(_delete_everything(db, user))
        except Exception:
            db.rollback()


@router.post("/start")
def start_demo(response: Response, db: Session = Depends(get_db)):
    """Create a temporary demo account filled with sample data and log the visitor in."""
    if not SAMPLE_FILE.exists():
        raise HTTPException(status_code=503, detail="Sample data is not available")

    _remove_expired(db)
    count = db.scalar(select(func.count()).select_from(User).where(User.role == "demo"))
    if count >= MAX_DEMO_ACCOUNTS:
        raise HTTPException(
            status_code=429, detail="The demo is busy right now. Please try again in a few minutes"
        )

    repo = UserRepository(db)
    user = repo.create(
        business_name="Demo Store",
        email=f"demo_{uuid.uuid4().hex[:12]}@example.com",
        password_hash=hash_password(secrets.token_urlsafe(32)),  # nobody knows this password
    )
    user.role = "demo"
    user.is_verified = True
    repo.save(user)

    folder = settings.storage_dir / "uploads" / str(user.user_id)
    folder.mkdir(parents=True, exist_ok=True)
    stored = folder / f"{uuid.uuid4().hex}.csv"
    shutil.copyfile(SAMPLE_FILE, stored)
    size_mb = Decimal(stored.stat().st_size) / Decimal(1024 * 1024)
    upload = UploadRepository(db).create(
        user_id=user.user_id,
        file_name="sample_sales.csv",
        file_path=str(stored),
        size_mb=round(size_mb, 2),
    )
    record_event(db, user.user_id, "file_uploaded", "File uploaded: sample_sales.csv")

    process_upload(upload.upload_id, False)  # runs now, so the dashboard is ready on arrival
    db.refresh(upload)
    if upload.upload_status != "completed":
        _remove_files(_delete_everything(db, user))
        raise HTTPException(status_code=500, detail="Could not prepare the demo. Please try again")

    token = create_access_token(str(user.user_id), "demo")
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        max_age=int(DEMO_LIFETIME.total_seconds()),
    )
    return {"message": "Demo started"}
