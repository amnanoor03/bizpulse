import uuid
from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.database import SessionLocal
from app.main import app
from app.models.forecast import ForecastRun
from app.models.user import User
from app.repositories.forecast_repository import ForecastRepository

client = TestClient(app)
WEEK = [10, 20, 30, 40, 50, 60, 70]


def csv_for(days: int, start: date) -> bytes:
    """One row per day with a weekly pattern; quantity 1, so the price is the revenue."""
    lines = ["Date,Product Name,Quantity Sold,Unit Price,Total Revenue"]
    for i in range(days):
        value = WEEK[(start + timedelta(days=i)).weekday()]
        lines.append(f"{start + timedelta(days=i)},A,1,{value},{value}")
    return ("\n".join(lines) + "\n").encode()


def login_new_user() -> str:
    client.cookies.clear()
    email = f"fc_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/auth/register",
        json={"business_name": "Forecast Store", "email": email, "password": "Test1234"},
    )
    client.post("/auth/login", json={"email": email, "password": "Test1234"})
    return email


def upload(content: bytes) -> None:
    r = client.post("/uploads", files={"file": ("sales.csv", content, "text/csv")})
    assert r.status_code == 202


def stored_forecast(email: str):
    """(run, points, number of runs) of this user, read straight from the database."""
    db = SessionLocal()
    try:
        user_id = db.scalar(select(User.user_id).where(User.email == email))
        run, points = ForecastRepository(db).latest_for_user(user_id)
        count = db.scalar(
            select(func.count()).select_from(ForecastRun).where(ForecastRun.user_id == user_id)
        )
        return run, points, count
    finally:
        db.close()


def test_upload_creates_a_stored_30_day_forecast():
    email = login_new_user()
    upload(csv_for(60, date(2026, 1, 1)))  # the data ends on 1 March 2026
    run, points, _ = stored_forecast(email)
    assert run is not None and len(points) == 30
    assert points[0].forecast_date == date(2026, 3, 2)
    assert points[-1].forecast_date == date(2026, 3, 31)
    assert all(p.lower_bound <= p.predicted_revenue <= p.upper_bound for p in points)
    assert run.wmape is not None and run.baseline_wmape is not None


def test_too_little_data_makes_no_forecast_and_does_not_fail_the_upload():
    email = login_new_user()
    upload(csv_for(5, date(2026, 1, 1)))
    run, points, _ = stored_forecast(email)
    assert run is None and points == []


def test_a_new_upload_replaces_the_old_forecast():
    email = login_new_user()
    upload(csv_for(60, date(2026, 1, 1)))
    upload(csv_for(10, date(2026, 3, 2)))  # ten more days
    run, points, count = stored_forecast(email)
    assert count == 1  # only the newest forecast is kept
    assert points[0].forecast_date == date(2026, 3, 12)