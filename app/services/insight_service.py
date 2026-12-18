from collections import defaultdict
from datetime import timedelta

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.repositories.daily_sales_repository import DailySalesRepository
from app.repositories.forecast_repository import ForecastRepository
from app.repositories.insight_repository import InsightRepository
from app.services.dashboard_service import DashboardService
from app.services.insight_generator import build_rule_based_insight

WEEKDAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MIN_SALES_DAYS_FOR_WEEKDAY = 20  # a weekday statement needs enough days to mean something
MIN_LIFT_PERCENT = 10.0  # the best weekday must beat the average day by at least this much
MODEL_NAME = "rules-v1"


class InsightService:
    """Collects the facts of one business and stores a written insight (SRS FR-7)."""

    def __init__(self, db: Session):
        self.dashboard = DashboardService(db)
        self.daily = DailySalesRepository(db)
        self.forecasts = ForecastRepository(db)
        self.insights = InsightRepository(db)

    def collect_facts(self, user_id) -> dict | None:
        """Only aggregated figures, no raw rows. None when the user has no data."""
        kpis = self.dashboard.calculate_kpis(user_id)
        if not kpis["has_data"]:
            return None

        rows = self.daily.revenue_by_day(user_id)
        days_of_data = (rows[-1][0] - rows[0][0]).days + 1
        facts = {
            "total_revenue": kpis["total_revenue"],
            "days_of_data": days_of_data,
            "top_product": kpis["top_product"]["name"],
            "top_units": kpis["top_product"]["units_sold"],
            "growth_rate": kpis["growth_rate"],
            "best_weekday": None,
            "best_weekday_lift": None,
            "forecast_total": None,
            "forecast_change": None,
            "forecast_accuracy": None,
            "baseline_used": False,
        }

        # Strongest weekday: the average revenue of each weekday against the average day
        if len(rows) >= MIN_SALES_DAYS_FOR_WEEKDAY:
            by_weekday = defaultdict(list)
            for day, revenue in rows:
                by_weekday[day.weekday()].append(revenue)
            means = {wd: sum(v) / len(v) for wd, v in by_weekday.items()}
            overall = sum(revenue for _, revenue in rows) / len(rows)
            if overall > 0:
                best = max(means, key=means.get)
                lift = (means[best] / overall - 1) * 100
                if lift >= MIN_LIFT_PERCENT:
                    facts["best_weekday"] = WEEKDAY_NAMES[best]
                    facts["best_weekday_lift"] = round(lift, 1)

        # The stored forecast against the last 30 days
        last_30 = None
        if days_of_data >= 30:
            cutoff = rows[-1][0] - timedelta(days=29)
            last_30 = sum(revenue for day, revenue in rows if day >= cutoff)

        run, points = self.forecasts.latest_for_user(user_id)
        if run is not None and points:
            total = float(sum(p.predicted_revenue for p in points))
            facts["forecast_total"] = round(total, 2)
            if last_30:
                facts["forecast_change"] = round((total / last_30 - 1) * 100, 1)
            if run.wmape is not None:
                facts["forecast_accuracy"] = round(100 - float(run.wmape), 1)
            facts["baseline_used"] = run.model_type.startswith("Seasonal naive")
        return facts

    def generate_and_store(self, user_id, upload_id=None):
        """Returns the stored insight, or None when the user has no data."""
        facts = self.collect_facts(user_id)
        if facts is None:
            return None
        text = build_rule_based_insight(facts)
        return self.insights.save(user_id, text, "rule_based", MODEL_NAME, upload_id)


def refresh_insight(user_id, upload_id=None) -> None:
    """Background job: write a new insight after new data arrived.

    Runs with its own database session. A failure is only printed: it must never
    break the upload.
    """
    db = SessionLocal()
    try:
        InsightService(db).generate_and_store(user_id, upload_id)
    except Exception as exc:
        db.rollback()
        print(f"[insight] could not write the insight: {exc}")
    finally:
        db.close()