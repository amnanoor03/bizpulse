from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.services.anomaly_service import AnomalyService
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/kpis")
def kpis(
    start: date | None = None,
    end: date | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-5: the four KPI cards for the logged-in user (optional date filter)."""
    return DashboardService(db).calculate_kpis(current_user.user_id, start, end)


@router.get("/charts")
def charts(
    start: date | None = None,
    end: date | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-5: data for the revenue trend, product chart and weekday/month heatmap."""
    return DashboardService(db).chart_data(current_user.user_id, start, end)


@router.get("/alerts")
def alerts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-14: unusual sales days (sudden drops or spikes) in the user's recent data."""
    return AnomalyService(db).for_user(current_user.user_id)
