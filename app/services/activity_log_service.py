import uuid

from sqlalchemy.orm import Session

from app.repositories.activity_log_repository import ActivityLogRepository


def record_event(db: Session, user_id: uuid.UUID, event_type: str, detail: str = "") -> None:
    """Write one Data Activity Log entry (SRS FR-11).

    Never raises: a failed log entry must not break the user's real action.
    The detail must never contain raw sales data.
    """
    try:
        ActivityLogRepository(db).add(user_id, event_type, detail)
    except Exception:
        db.rollback()