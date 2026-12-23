import uuid
from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
WEEK = [10, 20, 30, 40, 50, 60, 70]

# A distinctive product name and amount, so we can prove they never reach the log
SECRET_CSV = (
    "Date,Product Name,Quantity Sold,Unit Price,Total Revenue\n"
    "2026-01-01,SecretWidget,1,98765,98765\n"
    "2026-01-02,SecretWidget,2,98765,197530\n"
).encode()
BAD_CSV = b"Foo,Bar\n1,2\n"  # none of the five required columns


def csv_for(days: int, start: date) -> bytes:
    lines = ["Date,Product Name,Quantity Sold,Unit Price,Total Revenue"]
    for i in range(days):
        value = WEEK[(start + timedelta(days=i)).weekday()]
        lines.append(f"{start + timedelta(days=i)},A,1,{value},{value}")
    return ("\n".join(lines) + "\n").encode()


def login_new_user() -> None:
    client.cookies.clear()
    email = f"act_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/auth/register",
        json={"business_name": "Log Store", "email": email, "password": "Test1234"},
    )
    client.post("/auth/login", json={"email": email, "password": "Test1234"})


def event_types() -> list[str]:
    return [e["event_type"] for e in client.get("/activity").json()]


def test_activity_log_requires_login():
    client.cookies.clear()
    assert client.get("/activity").status_code == 401


def test_activity_page_and_script_are_served():
    r = client.get("/activity-page")
    assert r.status_code == 200 and "Data activity log" in r.text
    assert client.get("/static/js/activity.js").status_code == 200


def test_new_user_starts_with_an_empty_log():
    login_new_user()
    assert client.get("/activity").json() == []


def test_upload_processing_and_report_are_logged():
    login_new_user()
    client.post("/uploads", files={"file": ("s.csv", csv_for(60, date(2026, 1, 1)), "text/csv")})
    types = event_types()
    assert "file_uploaded" in types and "data_processed" in types

    assert client.post("/reports").status_code == 201
    assert "report_generated" in event_types()


def test_user_sees_only_their_own_log():
    login_new_user()
    client.post("/uploads", files={"file": ("a.csv", SECRET_CSV, "text/csv")})
    assert len(client.get("/activity").json()) == 2  # uploaded + processed

    login_new_user()  # a different user now
    assert client.get("/activity").json() == []
    client.post("/uploads", files={"file": ("b.csv", SECRET_CSV, "text/csv")})
    entries = client.get("/activity").json()
    assert sorted(e["event_type"] for e in entries) == ["data_processed", "file_uploaded"]
    assert all("a.csv" not in e["detail"] for e in entries)  # nothing from the first user


def test_log_holds_no_raw_sales_data():
    login_new_user()
    client.post("/uploads", files={"file": ("sales.csv", SECRET_CSV, "text/csv")})
    text = client.get("/activity").text
    assert "sales.csv" in text  # the file name is allowed
    assert "SecretWidget" not in text  # product names are not
    assert "98765" not in text and "197530" not in text  # amounts are not


def test_failed_processing_is_logged_without_the_error_text():
    login_new_user()
    client.post("/uploads", files={"file": ("bad.csv", BAD_CSV, "text/csv")})
    entries = client.get("/activity").json()
    types = [e["event_type"] for e in entries]
    assert "file_uploaded" in types and "processing_failed" in types
    assert "data_processed" not in types
    failed = next(e for e in entries if e["event_type"] == "processing_failed")
    assert failed["detail"] == "bad.csv: processing failed"