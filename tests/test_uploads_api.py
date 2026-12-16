import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
SAMPLE = Path("sample_data/sales_clean.csv")


def login_new_user() -> None:
    email = f"up_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/auth/register",
        json={"business_name": "Upload Store", "email": email, "password": "Test1234"},
    )
    client.post("/auth/login", json={"email": email, "password": "Test1234"})


def test_upload_requires_login():
    client.cookies.clear()
    r = client.post("/uploads", files={"file": ("a.csv", b"x", "text/csv")})
    assert r.status_code == 401


def test_upload_accepts_csv_and_returns_pending():
    client.cookies.clear()
    login_new_user()
    r = client.post("/uploads", files={"file": ("sales.csv", SAMPLE.read_bytes(), "text/csv")})
    assert r.status_code == 202
    assert r.json()["status"] == "pending"


def test_upload_rejects_wrong_file_type():
    client.cookies.clear()
    login_new_user()
    r = client.post("/uploads", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert r.status_code == 415


def test_upload_rejects_empty_file():
    client.cookies.clear()
    login_new_user()
    r = client.post("/uploads", files={"file": ("empty.csv", b"", "text/csv")})
    assert r.status_code == 422


def test_upload_rejects_file_over_10_mb():
    client.cookies.clear()
    login_new_user()
    big = b"a" * (10 * 1024 * 1024 + 10)
    r = client.post("/uploads", files={"file": ("big.csv", big, "text/csv")})
    assert r.status_code == 413