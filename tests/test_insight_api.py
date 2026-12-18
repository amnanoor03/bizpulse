import uuid
from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
WEEK = [10, 20, 30, 40, 50, 60, 70]

# Jan 1000 + Feb 1500 + Mar 500: total 3000, best product A (25 units), growth +50%
KNOWN_CSV = (
    "Date,Product Name,Quantity Sold,Unit Price,Total Revenue\n"
    "2026-01-10,A,10,100,1000\n"
    "2026-02-10,A,15,100,1500\n"
    "2026-03-10,B,5,100,500\n"
).encode()


def csv_for(days: int, start: date) -> bytes:
    lines = ["Date,Product Name,Quantity Sold,Unit Price,Total Revenue"]
    for i in range(days):
        value = WEEK[(start + timedelta(days=i)).weekday()]
        lines.append(f"{start + timedelta(days=i)},A,1,{value},{value}")
    return ("\n".join(lines) + "\n").encode()


def login_new_user() -> None:
    client.cookies.clear()
    email = f"ins_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/auth/register",
        json={"business_name": "Insight Store", "email": email, "password": "Test1234"},
    )
    client.post("/auth/login", json={"email": email, "password": "Test1234"})


def upload(content: bytes) -> None:
    r = client.post("/uploads", files={"file": ("sales.csv", content, "text/csv")})
    assert r.status_code == 202


def test_insight_endpoints_require_login():
    client.cookies.clear()
    assert client.get("/insights/latest").status_code == 401
    assert client.post("/insights/refresh").status_code == 401


def test_new_user_has_no_insight():
    login_new_user()
    assert client.get("/insights/latest").json()["has_insight"] is False


def test_insight_is_created_after_an_upload():
    login_new_user()
    upload(KNOWN_CSV)
    body = client.get("/insights/latest").json()
    assert body["has_insight"] is True and body["source"] == "rule_based"
    assert "PKR 3,000" in body["text"]
    assert "A is your best-selling product" in body["text"]
    assert "grew by 50.0%" in body["text"]
    assert "forecast" not in body["text"].lower()  # only 3 sales days: no forecast yet
    assert len(body["text"].split()) <= 150


def test_insight_with_forecast_and_strongest_weekday():
    login_new_user()
    upload(csv_for(60, date(2026, 1, 1)))
    text = client.get("/insights/latest").json()["text"]
    assert "forecast for the next 30 days" in text
    assert "Sunday is your strongest day" in text  # Sunday is the biggest day in this data


def test_refresh_rebuilds_forecast_and_insight():
    login_new_user()
    upload(csv_for(60, date(2026, 1, 1)))
    r = client.post("/insights/refresh")
    assert r.status_code == 200 and r.json()["has_insight"] is True
    assert "forecast" in r.json()["text"].lower()


def test_user_cannot_see_another_users_insight():
    login_new_user()
    upload(KNOWN_CSV)
    login_new_user()  # a different user now
    assert client.get("/insights/latest").json()["has_insight"] is False


def test_dashboard_page_has_the_insight_panel():
    r = client.get("/dashboard")
    assert r.status_code == 200 and "Business insight" in r.text