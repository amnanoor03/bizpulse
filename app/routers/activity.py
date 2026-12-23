from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.repositories.activity_log_repository import ActivityLogRepository

router = APIRouter(prefix="/activity", tags=["activity"])


@router.get("")
def list_activity(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-11: the logged-in user's own Data Activity Log, newest first."""
    entries = ActivityLogRepository(db).list_for_user(current_user.user_id)
    return [
        {
            "event_type": e.event_type,
            "detail": e.detail,
            "created_at": e.created_at.isoformat(),
        }
        for e in entries
    ]