"""Timing test for SRS PER-2: a CSV close to 10 MB must be processed within 60 seconds.

Run it from the project folder:  python scripts\timing_test_10mb.py
It creates a throw-away user, uploads a ~9.4 MB file through the real API, prints the
timings, and deletes everything it created. It is not part of the app.
"""
import sys
from pathlib import Path

# Let this script find the `app` package when it is started from the project folder
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import shutil
import time
import uuid

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.config import settings
from app.database import SessionLocal
from app.main import app
from app.models.ai_insight import AIInsight
from app.models.etl_run import ETLRun
from app.models.file_upload import FileUpload
from app.models.forecast import Forecast, ForecastRun
from app.models.report import Report
from app.models.sales_record import SalesRecord
from app.models.user import User

DAYS = 800
PRODUCTS = 300  # 800 days x 300 products = 240,000 rows
LIMIT_BYTES = 10 * 1024 * 1024  # the upload limit (SRS CO-7)


def make_csv() -> bytes:
    """One row per product per day: every row is different, so none is removed as a duplicate."""
    rng = np.random.default_rng(7)
    days = pd.date_range("2024-01-01", periods=DAYS, freq="D")
    n = DAYS * PRODUCTS
    df = pd.DataFrame({
        "Date": np.repeat(days.strftime("%Y-%m-%d").to_numpy(), PRODUCTS),
        "Product Name": np.tile([f"Product {i:03d}" for i in range(PRODUCTS)], DAYS),
        "Quantity Sold": rng.integers(1, 21, n),
        "Unit Price": np.tile(rng.integers(100, 5000, PRODUCTS), DAYS),
    })
    df["Total Revenue"] = df["Quantity Sold"] * df["Unit Price"]
    return df.to_csv(index=False).encode()


def cleanup(email: str) -> None:
    """Remove the test user, all its rows and its files."""
    db = SessionLocal()
    try:
        user_id = db.scalar(select(User.user_id).where(User.email == email))
        if user_id is None:
            return
        runs = select(ForecastRun.run_id).where(ForecastRun.user_id == user_id)
        uploads = select(FileUpload.upload_id).where(FileUpload.user_id == user_id)
        db.execute(delete(Forecast).where(Forecast.run_id.in_(runs)))
        db.execute(delete(ForecastRun).where(ForecastRun.user_id == user_id))
        db.execute(delete(AIInsight).where(AIInsight.user_id == user_id))
        db.execute(delete(Report).where(Report.user_id == user_id))
        db.execute(delete(ETLRun).where(ETLRun.upload_id.in_(uploads)))
        db.execute(delete(SalesRecord).where(SalesRecord.user_id == user_id))
        db.execute(delete(FileUpload).where(FileUpload.user_id == user_id))
        db.execute(delete(User).where(User.user_id == user_id))
        db.commit()
        for kind in ("uploads", "reports"):
            shutil.rmtree(settings.storage_dir / kind / str(user_id), ignore_errors=True)
    finally:
        db.close()


def main() -> None:
    print("Making the test file (a few seconds)...")
    content = make_csv()
    print(f"file: {DAYS * PRODUCTS:,} rows, {len(content) / (1024 * 1024):.2f} MB (limit 10 MB)")
    if len(content) >= LIMIT_BYTES:
        print("The file is over 10 MB, so the upload would be refused. Lower DAYS and run again.")
        return

    client = TestClient(app)
    email = f"big_{uuid.uuid4().hex[:8]}@example.com"
    try:
        client.post(
            "/auth/register",
            json={"business_name": "Timing Store", "email": email, "password": "Test1234"},
        )
        client.post("/auth/login", json={"email": email, "password": "Test1234"})

        print("Uploading and processing (this can take a minute)...")
        started = time.perf_counter()
        r = client.post("/uploads", files={"file": ("big.csv", content, "text/csv")})
        whole_request = time.perf_counter() - started
        print("upload status code:", r.status_code)
        if r.status_code != 202:
            print(r.text)
            return

        status = client.get(f"/uploads/{r.json()['upload_id']}/status").json()
        etl = status.get("etl") or {}
        print("status:", status["status"], "| error:", etl.get("error_message"))
        print(f"rows read: {etl.get('rows_read', 0):,} | rows loaded: {etl.get('rows_loaded', 0):,}")
        seconds = etl.get("duration_s")
        print(f"cleaning + loading time: {seconds} s   (SRS PER-2: within 60 s)")
        print(f"whole request incl. forecast and insight: {whole_request:.1f} s")
        if status["status"] == "completed" and seconds is not None:
            print("PER-2:", "PASS" if seconds <= 60 else "FAIL")

        for path in ("/dashboard/kpis", "/dashboard/charts", "/forecast", "/insights/latest"):
            t = time.perf_counter()
            resp = client.get(path)
            print(f"GET {path}: {resp.status_code} in {time.perf_counter() - t:.2f} s")
        t = time.perf_counter()
        resp = client.post("/reports")
        print(f"POST /reports: {resp.status_code} in {time.perf_counter() - t:.2f} s (SRS PER-4: within 10 s)")
    finally:
        cleanup(email)
        print("test data removed")


if __name__ == "__main__":
    main()