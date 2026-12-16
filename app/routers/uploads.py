import uuid
from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.repositories.upload_repository import UploadRepository

router = APIRouter(prefix="/uploads", tags=["uploads"])

ALLOWED_SUFFIXES = {".csv", ".xlsx"}  # SRS CO-7 / BR-1
MAX_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB (SRS CO-7 / BR-3)


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def upload_file(
    file: UploadFile,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-3: accept a sales file, store it privately and register it as 'pending'."""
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
    return {"upload_id": str(upload.upload_id), "status": upload.upload_status}