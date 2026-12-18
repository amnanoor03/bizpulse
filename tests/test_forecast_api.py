import uuid
from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
WEEK = [10, 20, 30, 40, 50, 60, 70]


def csv_for(days: int, start: date) -> bytes:
    lines = ["Date,Product Name,Quantity Sold,Unit Price,Total Revenue"]
    for i in range(days):
        value = WEEK[(start + timedelta(days=i)).weekday()]
        lines.append(f"{start + timedelta(days=i)},A,1,{value},{value}")
    return ("\n".join(lines) + "\n").encode()


def login_new_user() -> None:
    client.cookies.clear()
    email = f"fapi_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/auth/register",
        json={"business_name": "Forecast API Store", "email": email, "password": "Test1234"},
    )
    client.post("/auth/login", json={"email": email, "password": "Test1234"})


def upload(content: bytes) -> None:
    r = client.post("/uploads", files={"file": ("sales.csv", content, "text/csv")})
    assert r.status_code == 202


def test_forecast_requires_login():
    client.cookies.clear()
    assert client.get("/forecast").status_code == 401


def test_new_user_is_asked_to_upload_data():
    login_new_user()
    body = client.get("/forecast").json()
    assert body["has_forecast"] is False and body["reason"] == "no_data"


def test_too_little_data_explains_how_much_is_needed():
    login_new_user()
    upload(csv_for(5, date(2026, 1, 1)))
    body = client.get("/forecast").json()
    assert body["has_forecast"] is False and body["reason"] == "not_enough_data"
    assert "30 days" in body["message"]


def test_forecast_has_history_30_days_accuracy_and_interval():
    login_new_user()
    upload(csv_for(60, date(2026, 1, 1)))
    f = client.get("/forecast").json()
    assert f["has_forecast"] is True
    assert len(f["forecast"]) == 30
    assert len(f["history"]) == 60  # fewer than 90 days exist, so all of them
    assert f["accuracy"] is not None and f["baseline_accuracy"] is not None
    assert all(p["lower"] <= p["predicted"] <= p["upper"] for p in f["forecast"])
    assert f["peak_day"]["revenue"] == max(p["predicted"] for p in f["forecast"])


def test_forecast_page_and_script_are_served():
    r = client.get("/forecast-page")
    assert r.status_code == 200 and "Sales forecast" in r.text
    assert client.get("/static/js/forecast.js").status_code == 200