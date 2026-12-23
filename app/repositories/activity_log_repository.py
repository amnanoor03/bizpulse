import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.activity_log import ActivityLog


class ActivityLogRepository:
    """All queries on the activity log. Every query is filtered by user_id (SRS PRV-3)."""

    def __init__(self, db: Session):
        self.db = db

    def add(self, user_id: uuid.UUID, event_type: str, detail: str = "") -> ActivityLog:
        entry = ActivityLog(user_id=user_id, event_type=event_type, detail=detail[:255])
        self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        return entry

    def list_for_user(self, user_id: uuid.UUID, limit: int = 100) -> list[ActivityLog]:
        return list(
            self.db.scalars(
                select(ActivityLog)
                .where(ActivityLog.user_id == user_id)
                .order_by(ActivityLog.created_at.desc())
                .limit(limit)
            )
        )