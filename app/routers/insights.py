from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.repositories.insight_repository import InsightRepository
from app.services.forecast_service import ForecastService
from app.services.forecaster import InsufficientDataError
from app.services.insight_service import InsightService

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
    try:
        ForecastService(db).generate_and_store(current_user.user_id)
    except InsufficientDataError:
        pass  # too little history: the insight is still written, without a forecast
    insight = InsightService(db).generate_and_store(current_user.user_id)
    if insight is None:
        return {"has_insight": False, "message": "Upload your sales data to get an insight."}
    return _body(insight)