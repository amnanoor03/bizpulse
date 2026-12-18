from datetime import date

from sqlalchemy.orm import Session

from app.repositories.sales_repository import SalesRepository


class DashboardService:
    """Calculates the KPI cards of the dashboard (SRS FR-5, SDD class Dashboard)."""

    def __init__(self, db: Session):
        self.sales = SalesRepository(db)

    def calculate_kpis(self, user_id, start: date | None = None, end: date | None = None) -> dict:
        total, count = self.sales.totals(user_id, start, end)
        if count == 0:
            return {"has_data": False}

        top = self.sales.top_product(user_id, start, end)
        return {
            "has_data": True,
            "total_revenue": float(total),
            "top_product": {"name": top[0], "units_sold": top[1]},
            "growth_rate": self._growth_rate(user_id, start, end),
            "avg_order_value": float(round(total / count, 2)),
        }

    def _growth_rate(self, user_id, start, end) -> float | None:
        """Percent change of the latest full month against the month before it."""
        months = self.sales.revenue_by_month(user_id, start, end)
        if len(months) < 3:  # need two full months and the (maybe partial) current one
            return None
        previous, latest = months[-3][1], months[-2][1]  # the last month may be partial
        if previous == 0:
            return None
        return float(round((latest - previous) / previous * 100, 1))