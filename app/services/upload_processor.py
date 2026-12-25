import time
import uuid
from decimal import Decimal
from pathlib import Path

from sqlalchemy import delete, insert, select

from app.database import SessionLocal
from app.models.ai_insight import AIInsight
from app.models.etl_run import ETLRun
from app.models.forecast import Forecast, ForecastRun
from app.models.file_upload import FileUpload
from app.models.sales_record import SalesRecord
from app.services.activity_log_service import record_event
from app.services.etl_pipeline import ETLError, run_file
from app.services.forecast_service import refresh_forecast
from app.services.insight_service import refresh_insight


def _price(value) -> Decimal:
    return Decimal(str(round(float(value), 2)))


def process_upload(upload_id: uuid.UUID, dayfirst: bool = False, replace: bool = False) -> None:
    """Clean one uploaded file and load it into sales_data (SRS FR-4).

    Runs after the upload response was sent, with its own database session.
    When new rows were added, the user's forecast is refreshed at the very end.
    """
    db = SessionLocal()
    started = time.perf_counter()
    user_id = None
    should_forecast = False
    try:
        upload = db.get(FileUpload, upload_id)
        if upload is None:
            return
        user_id = upload.user_id
        upload.upload_status = "processing"
        db.commit()

        try:
            result = run_file(Path(upload.file_path), dayfirst=dayfirst)
            df = result.data
            upload.column_mapping = result.column_matches or None
            if replace:  # start fresh: old rows, forecast and insight go in the same transaction
                run_ids = select(ForecastRun.run_id).where(ForecastRun.user_id == upload.user_id)
                db.execute(delete(Forecast).where(Forecast.run_id.in_(run_ids)))
                db.execute(delete(ForecastRun).where(ForecastRun.user_id == upload.user_id))
                db.execute(delete(AIInsight).where(AIInsight.user_id == upload.user_id))
                db.execute(delete(SalesRecord).where(SalesRecord.user_id == upload.user_id))

            # Skip rows this user already has (same date, product, quantity, price)
            existing: set = set()
            if len(df):
                found = db.execute(
                    select(
                        SalesRecord.sale_date,
                        SalesRecord.product_name,
                        SalesRecord.quantity_sold,
                        SalesRecord.unit_price,
                    ).where(
                        SalesRecord.user_id == upload.user_id,
                        SalesRecord.sale_date.between(df["Date"].min(), df["Date"].max()),
                    )
                )
                existing = {(r[0], r[1], r[2], _price(r[3])) for r in found}

            records, skipped = [], 0
            for row in df.to_dict("records"):
                key = (row["Date"], row["Product Name"], int(row["Quantity Sold"]), _price(row["Unit Price"]))
                if key in existing:
                    skipped += 1
                    continue
                existing.add(key)
                records.append(
                    {
                        "record_id": uuid.uuid4(),
                        "user_id": upload.user_id,
                        "upload_id": upload.upload_id,
                        "sale_date": row["Date"],
                        "product_name": row["Product Name"],
                        "quantity_sold": int(row["Quantity Sold"]),
                        "unit_price": _price(row["Unit Price"]),
                        "total_revenue": Decimal(str(round(float(row["Total Revenue"]), 2))),
                    }
                )

            if records:
                db.execute(insert(SalesRecord), records)  # one bulk insert
            db.add(
                ETLRun(
                    upload_id=upload.upload_id,
                    rows_read=result.rows_read,
                    rows_loaded=len(records),
                    duplicates_removed=result.duplicates_removed + skipped,
                    rows_dropped=result.rows_dropped + result.rows_rejected,
                    revenue_mismatches=result.revenue_mismatches,
                    duration_s=Decimal(str(round(time.perf_counter() - started, 2))),
                )
            )
            upload.upload_status = "completed"
            db.commit()  # rows, counters and status are saved together
            should_forecast = len(records) > 0
            record_event(db, user_id, "data_processed", f"{upload.file_name}: {len(records)} new rows loaded")
            if replace:
                record_event(db, user_id, "data_replaced", "Previous sales data replaced")

        except Exception as exc:  # any failure: keep the file, record the reason
            db.rollback()
            message = str(exc) if isinstance(exc, ETLError) else f"Unexpected error: {exc}"
            upload = db.get(FileUpload, upload_id)
            upload.upload_status = "failed"
            db.add(
                ETLRun(
                    upload_id=upload_id,
                    error_message=message[:1000],
                    duration_s=Decimal(str(round(time.perf_counter() - started, 2))),
                )
            )
            db.commit()
            record_event(db, user_id, "processing_failed", f"{upload.file_name}: processing failed")
    finally:
        db.close()

    # New data arrived: refresh the forecast, then the insight (each handles its own errors)
    if should_forecast and user_id is not None:
        refresh_forecast(user_id)
        refresh_insight(user_id, upload_id)

