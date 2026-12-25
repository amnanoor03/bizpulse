import csv
import io
import os
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.database import Base, get_db
from app.dependencies import get_current_user
from app.models import activity_log, report  # noqa: F401  (registers those tables)
from app.models.ai_insight import AIInsight
from app.models.etl_run import ETLRun
from app.models.file_upload import FileUpload
from app.models.forecast import Forecast, ForecastRun
from app.models.sales_record import SalesRecord
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.security import hash_password, verify_password
from app.services.activity_log_service import record_event

router = APIRouter(tags=["account"])

PROFILE_PAGE = Path(__file__).resolve().parent.parent / "templates" / "profile.html"


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    business_name: str = Field(min_length=1, max_length=255)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def needs_a_number(cls, value: str) -> str:
        if not any(ch.isdigit() for ch in value):
            raise ValueError("Password must contain at least one number")
        return value


class DeleteAccount(BaseModel):
    password: str = Field(min_length=1, max_length=128)


def _safe_cell(value):
    """SEC-11: stop spreadsheet programs from running text that starts like a formula."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


@router.get("/profile-page", response_class=HTMLResponse)
def profile_page():
    if not PROFILE_PAGE.exists():
        raise HTTPException(status_code=404, detail="Profile page not found")
    return HTMLResponse(PROFILE_PAGE.read_text(encoding="utf-8"))


@router.get("/account/me")
def account_me(current_user: User = Depends(get_current_user)):
    return {
        "business_name": current_user.business_name,
        "email": current_user.email,
        "role": current_user.role,
        "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
    }


@router.put("/account/profile")
def update_profile(
    data: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-10: change the business name."""
    current_user.business_name = data.business_name
    UserRepository(db).save(current_user)
    record_event(db, current_user.user_id, "profile_updated", "Business name changed")
    return {"message": "Profile updated", "business_name": current_user.business_name}


@router.post("/account/password")
def change_password(
    data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-10: change the password; the old one must be correct."""
    if not verify_password(data.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    if data.current_password == data.new_password:
        raise HTTPException(status_code=400, detail="New password must be different")
    current_user.password_hash = hash_password(data.new_password)
    UserRepository(db).save(current_user)
    record_event(db, current_user.user_id, "password_changed", "Password changed")
    return {"message": "Password changed"}


@router.get("/account/export")
def export_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-10: download all of the user's sales data as a CSV file."""
    buf = io.StringIO()
    buf.write("\ufeff")  # lets Excel read non-English product names correctly
    writer = csv.writer(buf)
    writer.writerow(["date", "product", "quantity", "unit_price", "total_revenue"])
    query = (
        select(
            SalesRecord.sale_date,
            SalesRecord.product_name,
            SalesRecord.quantity_sold,
            SalesRecord.unit_price,
            SalesRecord.total_revenue,
        )
        .where(SalesRecord.user_id == current_user.user_id)
        .order_by(SalesRecord.sale_date)
    )
    count = 0
    for row in db.execute(query):
        writer.writerow(
            [row.sale_date.isoformat(), _safe_cell(row.product_name), row.quantity_sold,
             str(row.unit_price), str(row.total_revenue)]
        )
        count += 1
    record_event(db, current_user.user_id, "data_exported", f"{count} rows exported")
    return Response(
        content=buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="bizpulse_data.csv"'},
    )


def _delete_everything(db: Session, user: User) -> list[str]:
    """Remove the user and all of their data. Returns file paths to delete from disk."""
    uid = user.user_id
    tables = Base.metadata.tables
    upload_ids = select(FileUpload.upload_id).where(FileUpload.user_id == uid)
    run_ids = select(ForecastRun.run_id).where(ForecastRun.user_id == uid)

    paths = list(db.scalars(select(FileUpload.file_path).where(FileUpload.user_id == uid)))
    reports = tables.get("reports")
    if reports is not None and "user_id" in reports.c and "file_path" in reports.c:
        paths += list(db.scalars(select(reports.c.file_path).where(reports.c.user_id == uid)))

    db.execute(delete(AIInsight).where(AIInsight.user_id == uid))
    db.execute(delete(Forecast).where(Forecast.run_id.in_(run_ids)))
    db.execute(delete(ForecastRun).where(ForecastRun.user_id == uid))
    for name in ("reports", "activity_logs"):
        table = tables.get(name)
        if table is not None and "user_id" in table.c:
            db.execute(delete(table).where(table.c.user_id == uid))
    db.execute(delete(SalesRecord).where(SalesRecord.user_id == uid))
    db.execute(delete(ETLRun).where(ETLRun.upload_id.in_(upload_ids)))
    db.execute(delete(FileUpload).where(FileUpload.user_id == uid))
    db.execute(delete(User).where(User.user_id == uid))
    db.commit()
    return [p for p in paths if p]


@router.post("/account/delete")
def delete_account(
    data: DeleteAccount,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-10: delete the account and all its data after the password is confirmed."""
    if not verify_password(data.password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Password is incorrect")
    paths = _delete_everything(db, current_user)
    for path in paths:
        try:
            os.remove(path)
        except OSError:
            pass
    response.delete_cookie("access_token")
    return {"message": "Account deleted"}

