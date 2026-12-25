import uuid
from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.database import SessionLocal
from app.main import app
from app.models.user import User
from app.services.activity_log_service import record_event

client = TestClient(app)
WEEK = [10, 20, 30, 40, 50, 60, 70]

SHOP_A = (
    "Date,Product Name,Quantity Sold,Unit Price,Total Revenue\n"
    "2026-01-01,SecretWidget,1,98765,98765\n"
    "2026-01-02,SecretWidget,2,98765,197530\n"
).encode()
BAD_CSV = b"Foo,Bar\n1,2\n"


def csv_for(days: int, start: date) -> bytes:
    lines = ["Date,Product Name,Quantity Sold,Unit Price,Total Revenue"]
    for i in range(days):
        value = WEEK[(start + timedelta(days=i)).weekday()]
        lines.append(f"{start + timedelta(days=i)},A,1,{value},{value}")
    return ("\n".join(lines) + "\n").encode()


def login_new_user() -> str:
    client.cookies.clear()
    email = f"rep_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/auth/register", json={"business_name": "Shop", "email": email, "password": "Test1234"})
    client.post("/auth/login", json={"email": email, "password": "Test1234"})
    return email


def upload(name: str, content: bytes, replace: bool = False) -> None:
    data = {"replace": "true"} if replace else {}
    r = client.post("/uploads", files={"file": (name, content, "text/csv")}, data=data)
    assert r.status_code == 202


def export_text() -> str:
    return client.get("/account/export").text


def test_replace_removes_the_old_shops_data():
    login_new_user()
    upload("a.csv", SHOP_A)
    assert "SecretWidget" in export_text()
    upload("b.csv", csv_for(60, date(2026, 3, 1)), replace=True)
    text = export_text()
    assert "SecretWidget" not in text
    assert len(text.strip().splitlines()) == 61  # header plus 60 rows


def test_without_replace_the_data_is_added():
    login_new_user()
    upload("a.csv", SHOP_A)
    upload("b.csv", csv_for(60, date(2026, 3, 1)))
    text = export_text()
    assert "SecretWidget" in text and ",A," in text


def test_failed_replace_keeps_the_old_data():
    login_new_user()
    upload("a.csv", SHOP_A)
    upload("bad.csv", BAD_CSV, replace=True)
    assert "SecretWidget" in export_text()


def test_fourth_refresh_of_the_day_is_refused():
    email = login_new_user()
    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.email == email))
        for _ in range(3):
            record_event(db, user.user_id, "insight_refreshed", "x")
    finally:
        db.close()
    r = client.post("/insights/refresh")
    assert r.status_code == 429 and "3 times" in r.json()["detail"]


def test_first_refresh_works():
    login_new_user()
    upload("b.csv", csv_for(60, date(2026, 1, 1)))
    r = client.post("/insights/refresh")
    assert r.status_code == 200 and r.json()["has_insight"]


def test_upload_page_has_the_replace_option():
    assert 'id="replace"' in client.get("/upload").text
