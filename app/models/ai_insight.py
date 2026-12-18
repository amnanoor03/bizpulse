import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.user import utcnow


class AIInsight(Base):
    """Table 'ai_insights': one written business insight (SDD data dictionary)."""

    __tablename__ = "ai_insights"

    insight_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.user_id"), index=True, nullable=False
    )
    upload_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("uploads.upload_id"), nullable=True
    )
    insight_text: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(String(20), nullable=False)  # rule_based (later: openai)
    model_used: Mapped[str] = mapped_column(String(100), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)