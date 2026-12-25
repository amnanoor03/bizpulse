from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.activity_log import ActivityLog
from app.models.user import User, utcnow
from app.repositories.insight_repository import InsightRepository
from app.services.forecast_service import ForecastService
from app.services.forecaster import InsufficientDataError
from app.services.activity_log_service import record_event
from app.services.insight_service import InsightService

MAX_REFRESHES_PER_DAY = 3  # SRS FR-7

router = APIRouter(prefix="/insights", tags=["insights"])


def _body(insight) -> dict:
    return {
        "has_insight": True,
        "text": insight.insight_text,
        "source": insight.source,
        "model_used": insight.model_used,
        "generated_at": insight.generated_at.isoformat(),
    }


@router.get("/latest")
def latest_insight(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-7: the newest business insight of the logged-in user."""
    insight = InsightRepository(db).latest_for_user(current_user.user_id)
    if insight is None:
        return {
            "has_insight": False,
            "message": "No insight yet. Upload sales data, or press Refresh insight.",
        }
    return _body(insight)


@router.post("/refresh")
def refresh_now(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Rebuild the forecast and the insight from the current data (takes a few seconds)."""
    today_start = utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    used = db.scalar(
        select(func.count())
        .select_from(ActivityLog)
        .where(
            ActivityLog.user_id == current_user.user_id,
            ActivityLog.event_type == "insight_refreshed",
            ActivityLog.created_at >= today_start,
        )
    )
    if used >= MAX_REFRESHES_PER_DAY:
        raise HTTPException(
            status_code=429, detail="You can refresh the insight 3 times a day. Try again tomorrow"
        )
    record_event(db, current_user.user_id, "insight_refreshed", "Insight refreshed")
    try:
        ForecastService(db).generate_and_store(current_user.user_id)
    except InsufficientDataError:
        pass  # too little history: the insight is still written, without a forecast
    insight = InsightService(db).generate_and_store(current_user.user_id)
    if insight is None:
        return {"has_insight": False, "message": "Upload your sales data to get an insight."}
    return _body(insight)
