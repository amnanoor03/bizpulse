import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.sales_record import SalesRecord


class SalesRepository:
    """All queries on sales_data. Every query is filtered by user_id (SRS PRV-3)."""

    def __init__(self, db: Session):
        self.db = db

    def _filter(self, user_id: uuid.UUID, start: date | None, end: date | None):
        conditions = [SalesRecord.user_id == user_id]
        if start:
            conditions.append(SalesRecord.sale_date >= start)
        if end:
            conditions.append(SalesRecord.sale_date <= end)
        return conditions

    def totals(self, user_id, start=None, end=None) -> tuple[Decimal, int]:
        """Total revenue and number of sales rows."""
        row = self.db.execute(
            select(func.coalesce(func.sum(SalesRecord.total_revenue), 0), func.count())
            .where(*self._filter(user_id, start, end))
        ).one()
        return Decimal(row[0]), int(row[1])

    def top_product(self, user_id, start=None, end=None) -> tuple[str, int] | None:
        """The product with the highest revenue, and the units sold of it."""
        row = self.db.execute(
            select(SalesRecord.product_name, func.sum(SalesRecord.quantity_sold))
            .where(*self._filter(user_id, start, end))
            .group_by(SalesRecord.product_name)
            .order_by(func.sum(SalesRecord.total_revenue).desc())
            .limit(1)
        ).first()
        return (row[0], int(row[1])) if row else None

    def revenue_by_month(self, user_id, start=None, end=None) -> list[tuple[date, Decimal]]:
        """Revenue per calendar month, oldest first."""
        month = func.date_trunc("month", SalesRecord.sale_date)
        rows = self.db.execute(
            select(month, func.sum(SalesRecord.total_revenue))
            .where(*self._filter(user_id, start, end))
            .group_by(month)
            .order_by(month)
        ).all()
        return [(r[0].date(), Decimal(r[1])) for r in rows]

    def revenue_by_product(
        self, user_id, start=None, end=None, limit: int = 10
    ) -> list[tuple[str, Decimal, int]]:
        """Revenue and units per product, best first."""
        rows = self.db.execute(
            select(
                SalesRecord.product_name,
                func.sum(SalesRecord.total_revenue),
                func.sum(SalesRecord.quantity_sold),
            )
            .where(*self._filter(user_id, start, end))
            .group_by(SalesRecord.product_name)
            .order_by(func.sum(SalesRecord.total_revenue).desc())
            .limit(limit)
        ).all()
        return [(r[0], Decimal(r[1]), int(r[2])) for r in rows]

    def revenue_by_weekday_and_month(
        self, user_id, start=None, end=None
    ) -> list[tuple[date, int, Decimal]]:
        """Revenue per (month, weekday). Weekday 1 = Monday ... 7 = Sunday."""
        month = func.date_trunc("month", SalesRecord.sale_date)
        weekday = func.extract("isodow", SalesRecord.sale_date)
        rows = self.db.execute(
            select(month, weekday, func.sum(SalesRecord.total_revenue))
            .where(*self._filter(user_id, start, end))
            .group_by(month, weekday)
            .order_by(month, weekday)
        ).all()
        return [(r[0].date(), int(r[1]), Decimal(r[2])) for r in rows]