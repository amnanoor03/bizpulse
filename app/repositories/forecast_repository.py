import math
import uuid
from decimal import Decimal

from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from app.models.forecast import Forecast, ForecastRun
from app.services.model_forecaster import ForecastResult


def _num(value, places: int) -> Decimal | None:
    """A float as a Decimal with fixed places; NaN becomes None."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    return Decimal(str(round(float(value), places)))


class ForecastRepository:
    """All queries on forecast_runs and forecasts. Every query is filtered by user_id."""

    def __init__(self, db: Session):
        self.db = db

    def save(self, user_id: uuid.UUID, result: ForecastResult) -> ForecastRun:
        """Store a forecast and delete this user's older ones, all in one transaction."""
        run = ForecastRun(
            user_id=user_id,
            model_type=result.model_name,
            mae=_num(result.mae, 4),
            wmape=_num(result.wmape, 4),
            baseline_wmape=_num(result.baseline_wmape, 4),
        )
        self.db.add(run)
        self.db.flush()  # gives the run its id, nothing is saved for good yet

        points = [
            {
                "forecast_id": uuid.uuid4(),
                "run_id": run.run_id,
                "forecast_date": day,
                "predicted_revenue": _num(value, 2),
                "lower_bound": _num(low, 2),
                "upper_bound": _num(high, 2),
            }
            for day, value, low, high in zip(
                result.dates, result.predicted, result.lower, result.upper
            )
        ]
        self.db.execute(insert(Forecast), points)

        # Keep only the newest forecast of this user
        old_runs = select(ForecastRun.run_id).where(
            ForecastRun.user_id == user_id, ForecastRun.run_id != run.run_id
        )
        self.db.execute(delete(Forecast).where(Forecast.run_id.in_(old_runs)))
        self.db.execute(
            delete(ForecastRun).where(
                ForecastRun.user_id == user_id, ForecastRun.run_id != run.run_id
            )
        )
        self.db.commit()
        self.db.refresh(run)
        return run

    def latest_for_user(self, user_id: uuid.UUID) -> tuple[ForecastRun | None, list[Forecast]]:
        """The newest forecast of this user and its days, or (None, [])."""
        run = self.db.scalar(
            select(ForecastRun)
            .where(ForecastRun.user_id == user_id)
            .order_by(ForecastRun.created_at.desc())
            .limit(1)
        )
        if run is None:
            return None, []
        points = list(
            self.db.scalars(
                select(Forecast).where(Forecast.run_id == run.run_id).order_by(Forecast.forecast_date)
            )
        )
        return run, points