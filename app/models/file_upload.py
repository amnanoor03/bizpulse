import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.user import utcnow


class FileUpload(Base):
    """Table 'uploads': one row per uploaded file (SDD data dictionary)."""

    __tablename__ = "uploads"

    upload_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.user_id"), index=True, nullable=False
    )
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_mb: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    # pending, processing, completed, failed
    upload_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    column_mapping: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)