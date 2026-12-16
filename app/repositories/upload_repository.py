import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.etl_run import ETLRun
from app.models.file_upload import FileUpload


class UploadRepository:
    """All database queries for the uploads table. Every query is filtered by user_id."""

    def __init__(self, db: Session):
        self.db = db

    def create(self, user_id: uuid.UUID, file_name: str, file_path: str, size_mb: Decimal) -> FileUpload:
        upload = FileUpload(
            user_id=user_id,
            file_name=file_name,
            file_path=file_path,
            file_size_mb=size_mb,
            upload_status="pending",
        )
        self.db.add(upload)
        self.db.commit()
        self.db.refresh(upload)
        return upload

    def get_for_user(self, upload_id: uuid.UUID, user_id: uuid.UUID) -> FileUpload | None:
        """Find an upload, but only if it belongs to this user."""
        return self.db.scalar(
            select(FileUpload).where(
                FileUpload.upload_id == upload_id, FileUpload.user_id == user_id
            )
        )

    def list_for_user(self, user_id: uuid.UUID) -> list[FileUpload]:
        return list(
            self.db.scalars(
                select(FileUpload)
                .where(FileUpload.user_id == user_id)
                .order_by(FileUpload.uploaded_at.desc())
            )
        )

    def get_etl_run(self, upload_id: uuid.UUID) -> ETLRun | None:
        """The cleaning record of an upload (call only after checking the owner)."""
        return self.db.scalar(select(ETLRun).where(ETLRun.upload_id == upload_id))