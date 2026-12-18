from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.repositories.daily_sales_repository import DailySalesRepository
from app.repositories.forecast_repository import ForecastRepository
from app.services.forecaster import InsufficientDataError, build_daily_series
from app.services.model_forecaster import forecast_with_models


class ForecastService:
    """Builds a user's forecast from their sales and stores it (SRS FR-6)."""

    def __init__(self, db: Session):
        self.daily = DailySalesRepository(db)
        self.runs = ForecastRepository(db)

    def generate_and_store(self, user_id):
        """Raises InsufficientDataError when the history is too short."""
        series = build_daily_series(self.daily.revenue_by_day(user_id))
        result = forecast_with_models(series)
        return self.runs.save(user_id, result)


def refresh_forecast(user_id) -> None:
    """Background job: rebuild the forecast after new data arrived.

    Runs with its own database session. Too little data is normal (no forecast yet),
    and any other failure is only printed: it must never break the upload.
    """
    db = SessionLocal()
    try:
        ForecastService(db).generate_and_store(user_id)
    except InsufficientDataError:
        pass
    except Exception as exc:
        db.rollback()
        print(f"[forecast] could not refresh the forecast: {exc}")
    finally:
        db.close()