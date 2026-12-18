from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.repositories.daily_sales_repository import DailySalesRepository
from app.repositories.forecast_repository import ForecastRepository
from app.services.forecaster import (
    MIN_DAYS_WITH_SALES,
    MIN_SPAN_DAYS,
    InsufficientDataError,
    build_daily_series,
)

router = APIRouter(prefix="/forecast", tags=["forecast"])

HISTORY_DAYS = 90  # how much recent history the chart shows next to the forecast


@router.get("")
def latest_forecast(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-6: the latest 30-day forecast with its interval and its backtest accuracy."""
    rows = DailySalesRepository(db).revenue_by_day(current_user.user_id)
    if not rows:
        return {"has_forecast": False, "reason": "no_data",
                "message": "Upload your sales data to get a forecast."}

    run, points = ForecastRepository(db).latest_for_user(current_user.user_id)
    if run is None:
        try:
            build_daily_series(rows)
        except InsufficientDataError as exc:
            return {"has_forecast": False, "reason": "not_enough_data", "message": str(exc)}
        return {"has_forecast": False, "reason": "pending",
                "message": "Your forecast is being prepared. Please check again in a moment."}

    series = build_daily_series(rows)
    history = series.iloc[-HISTORY_DAYS:]
    wmape = float(run.wmape) if run.wmape is not None else None
    baseline = float(run.baseline_wmape) if run.baseline_wmape is not None else None
    peak = max(points, key=lambda p: p.predicted_revenue)
    return {
        "has_forecast": True,
        "model": run.model_type,
        "baseline_used": run.model_type.startswith("Seasonal naive"),
        "mae": float(run.mae) if run.mae is not None else None,
        "wmape": wmape,
        "baseline_wmape": baseline,
        "accuracy": round(100 - wmape, 1) if wmape is not None else None,
        "baseline_accuracy": round(100 - baseline, 1) if baseline is not None else None,
        "peak_day": {"date": peak.forecast_date.isoformat(),
                     "revenue": float(peak.predicted_revenue)},
        "forecast_total": float(sum(p.predicted_revenue for p in points)),
        "history": [{"date": day.date().isoformat(), "revenue": float(v)}
                    for day, v in history.items()],
        "forecast": [
            {"date": p.forecast_date.isoformat(),
             "predicted": float(p.predicted_revenue),
             "lower": float(p.lower_bound),
             "upper": float(p.upper_bound)}
            for p in points
        ],
    }