import uuid
from sqlalchemy.orm import Session

from app.config import settings
from app.models.report import Report
from app.models.user import User, utcnow
from app.repositories.daily_sales_repository import DailySalesRepository
from app.repositories.forecast_repository import ForecastRepository
from app.repositories.insight_repository import InsightRepository
from app.repositories.report_repository import ReportRepository
from app.services.dashboard_service import DashboardService
from app.services.forecaster import InsufficientDataError, build_daily_series
from app.services.insight_service import InsightService
from app.services.report_pdf import ReportData, build_pdf

HISTORY_DAYS = 90  # days of history drawn next to the forecast
REPORT_TYPE = "business_summary"


class NoDataError(Exception):
    """The user has no sales data, so there is nothing to report."""


class ReportService:
    """Collects one user's figures and writes the PDF report (SRS FR-8)."""

    def __init__(self, db: Session):
        self.dashboard = DashboardService(db)
        self.daily = DailySalesRepository(db)
        self.forecasts = ForecastRepository(db)
        self.insights = InsightRepository(db)
        self.insight_service = InsightService(db)
        self.reports = ReportRepository(db)

    def _forecast_block(self, user_id) -> dict | None:
        run, points = self.forecasts.latest_for_user(user_id)
        if run is None or not points:
            return None
        try:
            series = build_daily_series(self.daily.revenue_by_day(user_id))
        except InsufficientDataError:
            return None
        history = series.iloc[-HISTORY_DAYS:]
        wmape = float(run.wmape) if run.wmape is not None else None
        baseline = float(run.baseline_wmape) if run.baseline_wmape is not None else None
        peak = max(points, key=lambda p: p.predicted_revenue)
        return {
            "model": run.model_type,
            "accuracy": round(100 - wmape, 1) if wmape is not None else None,
            "baseline_accuracy": round(100 - baseline, 1) if baseline is not None else None,
            "forecast_total": float(sum(p.predicted_revenue for p in points)),
            "peak_day": {"date": peak.forecast_date.isoformat(),
                         "revenue": float(peak.predicted_revenue)},
            "history": [{"date": day.date().isoformat(), "revenue": float(v)}
                        for day, v in history.items()],
            "forecast": [
                {"date": p.forecast_date.isoformat(), "predicted": float(p.predicted_revenue),
                 "lower": float(p.lower_bound), "upper": float(p.upper_bound)}
                for p in points
            ],
        }

    def collect(self, user: User) -> ReportData:
        kpis = self.dashboard.calculate_kpis(user.user_id)
        if not kpis["has_data"]:
            raise NoDataError()

        insight = self.insights.latest_for_user(user.user_id)
        if insight is None:
            insight = self.insight_service.generate_and_store(user.user_id)

        return ReportData(
            business_name=user.business_name,
            generated_on=utcnow().date(),
            kpis=kpis,
            charts=self.dashboard.chart_data(user.user_id),
            insight=insight.insight_text if insight else None,
            forecast=self._forecast_block(user.user_id),
        )

    def generate(self, user: User) -> Report:
        """Draw the PDF, save it in the user's private folder, and record it."""
        data = self.collect(user)
        folder = settings.storage_dir / "reports" / str(user.user_id)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{uuid.uuid4().hex}.pdf"  # random name, never chosen by the user
        try:
            build_pdf(path, data)
            return self.reports.create(user.user_id, REPORT_TYPE, str(path))
        except Exception:
            path.unlink(missing_ok=True)  # no half-made file is left behind (SRS UC-6)
            raise