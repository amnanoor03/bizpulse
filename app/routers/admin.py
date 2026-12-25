import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.activity_log import ActivityLog
from app.models.file_upload import FileUpload
from app.models.sales_record import SalesRecord
from app.models.user import User, utcnow
from app.services.activity_log_service import record_event

router = APIRouter(prefix="/admin", tags=["admin"])


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """FR-12: only accounts with the role 'admin' may use these routes."""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Administrators only")
    return current_user


def _count(db: Session, *conditions, table=User) -> int:
    return db.scalar(select(func.count()).select_from(table).where(*conditions)) or 0


class StatusChange(BaseModel):
    active: bool


@router.get("/overview")
def overview(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """Counts only. An administrator never sees sales rows (SRS FR-12)."""
    week_ago = utcnow() - timedelta(days=7)
    return {
        "users": _count(db, User.role != "demo"),
        "active_users": _count(db, User.role != "demo", User.is_active.is_(True)),
        "demo_accounts": _count(db, User.role == "demo"),
        "uploads": _count(db, table=FileUpload),
        "failed_uploads": _count(db, FileUpload.upload_status == "failed", table=FileUpload),
        "sales_rows": _count(db, table=SalesRecord),
        "events_7d": _count(db, ActivityLog.created_at >= week_ago, table=ActivityLog),
        "signups_7d": _count(db, User.role != "demo", User.created_at >= week_ago),
    }


@router.get("/users")
def list_users(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    accounts = list(
        db.scalars(
            select(User).where(User.role != "demo").order_by((User.role == "admin").desc(), User.created_at.desc()).limit(200)
        )
    )
    uploads = {
        r[0]: (r[1], r[2])
        for r in db.execute(
            select(
                FileUpload.user_id,
                func.count(),
                func.count().filter(FileUpload.upload_status == "failed"),
            ).group_by(FileUpload.user_id)
        )
    }
    rows = {
        r[0]: r[1]
        for r in db.execute(select(SalesRecord.user_id, func.count()).group_by(SalesRecord.user_id))
    }
    return [
        {
            "user_id": str(u.user_id),
            "email": u.email,
            "business_name": u.business_name,
            "role": u.role,
            "is_active": u.is_active,
            "created_at": u.created_at.isoformat() if u.created_at else None,
            "last_login": u.last_login.isoformat() if u.last_login else None,
            "uploads": uploads.get(u.user_id, (0, 0))[0],
            "failed_uploads": uploads.get(u.user_id, (0, 0))[1],
            "sales_rows": rows.get(u.user_id, 0),
        }
        for u in accounts
    ]


@router.get("/failures")
def failures(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """Recent failed uploads: who, which file name, when. No error text, no data."""
    found = db.execute(
        select(FileUpload.file_name, FileUpload.uploaded_at, User.email)
        .join(User, User.user_id == FileUpload.user_id)
        .where(FileUpload.upload_status == "failed")
        .order_by(FileUpload.uploaded_at.desc())
        .limit(20)
    ).all()
    return [
        {"file_name": f[0], "uploaded_at": f[1].isoformat() if f[1] else None, "email": f[2]}
        for f in found
    ]


@router.post("/users/{user_id}/active")
def set_active(
    user_id: uuid.UUID,
    data: StatusChange,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Account not found")
    if target.user_id == admin.user_id or target.role == "admin":
        raise HTTPException(status_code=400, detail="Administrator accounts cannot be changed here")
    target.is_active = data.active
    db.commit()
    record_event(
        db,
        target.user_id,
        "account_status",
        "Account reactivated by an administrator" if data.active else "Account deactivated by an administrator",
    )
    return {"user_id": str(target.user_id), "is_active": target.is_active}

