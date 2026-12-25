import uuid
from decimal import Decimal
from pathlib import Path

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    Form,
    HTTPException,
    Response,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.repositories.upload_repository import UploadRepository
from app.services.activity_log_service import record_event
from app.services.etl_pipeline import REQUIRED_COLUMNS
from app.services.upload_processor import process_upload

router = APIRouter(prefix="/uploads", tags=["uploads"])

ALLOWED_SUFFIXES = {".csv", ".xlsx"}  # SRS CO-7 / BR-1
MAX_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB (SRS CO-7 / BR-3)


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def upload_file(
    file: UploadFile,
    background_tasks: BackgroundTasks,
    dayfirst: bool = Form(False),
    replace: bool = Form(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-3: accept a sales file, store it privately, and clean it in the background."""
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(status_code=415, detail="Only .csv and .xlsx files are accepted")

    content = await file.read(MAX_SIZE_BYTES + 1)
    if len(content) > MAX_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="File is larger than 10 MB")
    if not content:
        raise HTTPException(status_code=422, detail="The file is empty")

    # Private folder per user, random file name (never the name the user chose)
    folder = settings.storage_dir / "uploads" / str(current_user.user_id)
    folder.mkdir(parents=True, exist_ok=True)
    stored_path = folder / f"{uuid.uuid4().hex}{suffix}"
    stored_path.write_bytes(content)

    size_mb = Decimal(len(content)) / Decimal(1024 * 1024)
    upload = UploadRepository(db).create(
        user_id=current_user.user_id,
        file_name=Path(file.filename).name[:255],
        file_path=str(stored_path),
        size_mb=round(size_mb, 2),
    )
    record_event(db, current_user.user_id, "file_uploaded", f"File uploaded: {upload.file_name}")
    # dayfirst: the owner says whether 03/04/2026 means 3 April (day first) or 4 March
    background_tasks.add_task(process_upload, upload.upload_id, dayfirst, replace)
    return {"upload_id": str(upload.upload_id), "status": upload.upload_status}


@router.get("/template")
def download_template(current_user: User = Depends(get_current_user)):
    """A CSV with the five required columns and one example row (SDD endpoint table)."""
    text = ",".join(REQUIRED_COLUMNS) + "\n2026-01-01,Example Product,2,100,200\n"
    return Response(
        content=text,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="bizpulse_template.csv"'},
    )


@router.get("/{upload_id}/status")
def upload_status(
    upload_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Poll the progress of one upload (only its owner can see it)."""
    repo = UploadRepository(db)
    upload = repo.get_for_user(upload_id, current_user.user_id)
    if upload is None:
        raise HTTPException(status_code=404, detail="Upload not found")

    body = {
        "upload_id": str(upload.upload_id),
        "file_name": upload.file_name,
        "column_mapping": upload.column_mapping,
        "status": upload.upload_status,
    }
    run = repo.get_etl_run(upload.upload_id)
    if run is not None:
        body["etl"] = {
            "rows_read": run.rows_read,
            "rows_loaded": run.rows_loaded,
            "duplicates_removed": run.duplicates_removed,
            "rows_dropped": run.rows_dropped,
            "revenue_mismatches": run.revenue_mismatches,
            "error_message": run.error_message,
            "duration_s": float(run.duration_s) if run.duration_s is not None else None,
        }
    return body


@router.get("")
def list_uploads(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload history of the logged-in user, newest first."""
    uploads = UploadRepository(db).list_for_user(current_user.user_id)
    return [
        {
            "upload_id": str(u.upload_id),
            "file_name": u.file_name,
            "status": u.upload_status,
            "uploaded_at": u.uploaded_at.isoformat(),
        }
        for u in uploads
    ]

