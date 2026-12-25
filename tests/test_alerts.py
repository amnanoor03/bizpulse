import uuid
from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.main import app
from app.services.anomaly_service import detect_anomalies

client = TestClient(app)


def steady(days=70, value=100.0, start=date(2026, 1, 1)):
    return {start + timedelta(days=d): value for d in range(days)}


def login_new_user():
    client.cookies.clear()
    email = f"alr_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/auth/register", json={"business_name": "Alert Shop", "email": email, "password": "Test1234"})
    client.post("/auth/login", json={"email": email, "password": "Test1234"})


def test_steady_sales_have_no_alerts():
    assert detect_anomalies(steady()) == []


def test_a_sudden_drop_is_flagged():
    daily = steady()
    last = max(daily)
    daily[last] = 20.0
    alerts = detect_anomalies(daily)
    assert len(alerts) == 1 and alerts[0]["kind"] == "drop" and alerts[0]["date"] == last.isoformat()


def test_a_sudden_spike_is_flagged():
    daily = steady()
    last = max(daily)
    daily[last] = 300.0
    alerts = detect_anomalies(daily)
    assert len(alerts) == 1 and alerts[0]["kind"] == "spike"


def test_a_regularly_closed_day_is_not_an_alert():
    daily = steady()
    for d in list(daily):
        if d.weekday() == 6:
            daily[d] = 0.0
    assert detect_anomalies(daily) == []


def test_too_little_history_gives_no_alerts():
    assert detect_anomalies(steady(days=20)) == []


def test_alerts_require_login():
    client.cookies.clear()
    assert client.get("/dashboard/alerts").status_code == 401


def test_new_user_has_no_alerts():
    login_new_user()
    body = client.get("/dashboard/alerts").json()
    assert body["alerts"] == [] and body["checked_through"] is None


def test_endpoint_reports_a_drop_in_uploaded_data():
    login_new_user()
    lines = ["Date,Product Name,Quantity Sold,Unit Price,Total Revenue"]
    for i in range(70):
        price = 20 if i == 69 else 100
        lines.append(f"{date(2026, 1, 1) + timedelta(days=i)},A,1,{price},{price}")
    client.post("/uploads", files={"file": ("drop.csv", ("\n".join(lines) + "\n").encode(), "text/csv")})
    body = client.get("/dashboard/alerts").json()
    assert len(body["alerts"]) == 1 and body["alerts"][0]["kind"] == "drop"


def test_dashboard_page_has_the_alerts_box():
    assert 'id="alerts"' in client.get("/dashboard").text
