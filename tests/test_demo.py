from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.database import SessionLocal
from app.main import app
from app.models.user import User, utcnow

client = TestClient(app)


def start_demo() -> str:
    client.cookies.clear()
    assert client.post("/demo/start").status_code == 200
    return client.get("/account/me").json()["email"]


def test_demo_start_logs_in_with_sample_data():
    start_demo()
    assert client.get("/auth/me").json()["business_name"] == "Demo Store"
    rows = client.get("/account/export").text.strip().splitlines()
    assert len(rows) > 100  # a header plus many sample sales rows


def test_demo_account_cannot_log_in_with_a_password():
    email = start_demo()
    client.cookies.clear()
    for password in ("Demo1234", "Test1234"):
        r = client.post("/auth/login", json={"email": email, "password": password})
        assert r.status_code == 401


def test_demo_is_refused_when_too_many_exist(monkeypatch):
    monkeypatch.setattr("app.routers.demo.MAX_DEMO_ACCOUNTS", 0)
    client.cookies.clear()
    assert client.post("/demo/start").status_code == 429


def test_old_demo_accounts_are_removed():
    old_email = start_demo()
    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.email == old_email))
        user.created_at = utcnow() - timedelta(hours=2)
        db.commit()
    finally:
        db.close()

    start_demo()  # starting a new demo cleans up the expired one
    db = SessionLocal()
    try:
        assert db.scalar(select(User).where(User.email == old_email)) is None
    finally:
        db.close()


def test_demo_button_is_on_the_home_and_login_pages():
    assert "data-demo-start" in client.get("/home").text
    assert "data-demo-start" in client.get("/").text
    assert client.get("/static/js/demo.js").status_code == 200
