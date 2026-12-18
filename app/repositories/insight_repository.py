import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ai_insight import AIInsight


class InsightRepository:
    """All queries on ai_insights. Every query is filtered by user_id (SRS PRV-3)."""

    def __init__(self, db: Session):
        self.db = db

    def save(
        self,
        user_id: uuid.UUID,
        text: str,
        source: str,
        model_used: str,
        upload_id: uuid.UUID | None = None,
    ) -> AIInsight:
        insight = AIInsight(
            user_id=user_id,
            upload_id=upload_id,
            insight_text=text,
            source=source,
            model_used=model_used,
        )
        self.db.add(insight)
        self.db.commit()
        self.db.refresh(insight)
        return insight

    def latest_for_user(self, user_id: uuid.UUID) -> AIInsight | None:
        return self.db.scalar(
            select(AIInsight)
            .where(AIInsight.user_id == user_id)
            .order_by(AIInsight.generated_at.desc())
            .limit(1)
        )