from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.sales_record import SalesRecord


class DailySalesRepository:
    """Daily revenue of one user, for the forecast. Filtered by user_id (SRS PRV-3)."""

    def __init__(self, db: Session):
        self.db = db

    def revenue_by_day(self, user_id) -> list[tuple[date, float]]:
        """One (date, revenue) pair per day that had sales, oldest first."""
        rows = self.db.execute(
            select(SalesRecord.sale_date, func.sum(SalesRecord.total_revenue))
            .where(SalesRecord.user_id == user_id)
            .group_by(SalesRecord.sale_date)
            .order_by(SalesRecord.sale_date)
        ).all()
        return [(r[0], float(r[1])) for r in rows]