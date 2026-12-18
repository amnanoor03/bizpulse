import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.user import utcnow


class ForecastRun(Base):
    """Table 'forecast_runs': one forecast and how well it tested (SDD data dictionary)."""

    __tablename__ = "forecast_runs"

    run_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.user_id"), index=True, nullable=False
    )
    model_type: Mapped[str] = mapped_column(String(50), nullable=False)
    mae: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    wmape: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    baseline_wmape: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Forecast(Base):
    """Table 'forecasts': one predicted day with its interval (SDD data dictionary)."""

    __tablename__ = "forecasts"

    forecast_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("forecast_runs.run_id"), index=True, nullable=False
    )
    forecast_date: Mapped[date] = mapped_column(Date, nullable=False)
    predicted_revenue: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    lower_bound: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    upper_bound: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)