import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Integer, Numeric, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class SalesRecord(Base):
    """Table 'sales_data': cleaned sales rows (SDD data dictionary)."""

    __tablename__ = "sales_data"
    __table_args__ = (
        # Speeds up "this user's sales between two dates" (SRS PER-1)
        Index("ix_sales_data_user_date", "user_id", "sale_date"),
        CheckConstraint("quantity_sold >= 0", name="ck_sales_quantity_nonneg"),
        CheckConstraint("unit_price >= 0", name="ck_sales_price_nonneg"),
    )

    record_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.user_id"), nullable=False)
    upload_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("uploads.upload_id"), nullable=False
    )
    sale_date: Mapped[date] = mapped_column(Date, nullable=False)
    product_name: Mapped[str] = mapped_column(String(255), nullable=False)
    quantity_sold: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    total_revenue: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)