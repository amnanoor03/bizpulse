import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

# 6 data rows: 1 duplicate, 1 negative quantity, 1 wrong total, 1 nearly empty row
SMALL_CSV = (
    "Date,Product Name,Quantity Sold,Unit Price,Total Revenue\n"
    "2026-01-01,A,2,100,200\n"
    "2026-01-01,A,2,100,200\n"
    "2026-01-02,B,3,50,150\n"
    "2026-01-03,C,-1,10,-10\n"
    "2026-01-04,D,1,100,999\n"
    "2026-01-05,,,,\n"
).encode()


def login_new_user() -> None:
    client.cookies.clear()
    email = f"proc_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/auth/register",
        json={"business_name": "Process Store", "email": email, "password": "Test1234"},
    )
    client.post("/auth/login", json={"email": email, "password": "Test1234"})


def upload(content: bytes, name: str = "sales.csv") -> str:
    r = client.post("/uploads", files={"file": (name, content, "text/csv")})
    assert r.status_code == 202
    return r.json()["upload_id"]


def test_upload_is_cleaned_and_loaded():
    login_new_user()
    upload_id = upload(SMALL_CSV)
    body = client.get(f"/uploads/{upload_id}/status").json()
    assert body["status"] == "completed"
    etl = body["etl"]
    assert etl["rows_read"] == 6
    assert etl["rows_loaded"] == 3  # A, B and D
    assert etl["duplicates_removed"] == 1
    assert etl["rows_dropped"] == 2  # the nearly empty row and the negative quantity
    assert etl["revenue_mismatches"] == 1


def test_same_file_twice_does_not_load_duplicates():
    login_new_user()
    upload(SMALL_CSV)
    second = upload(SMALL_CSV)
    etl = client.get(f"/uploads/{second}/status").json()["etl"]
    assert etl["rows_loaded"] == 0


def test_missing_columns_marks_upload_failed():
    login_new_user()
    upload_id = upload(b"Date,Product Name\n2026-01-01,A\n")
    body = client.get(f"/uploads/{upload_id}/status").json()
    assert body["status"] == "failed"
    assert "Missing columns" in body["etl"]["error_message"]


def test_other_user_cannot_see_an_upload():
    login_new_user()
    upload_id = upload(SMALL_CSV)
    login_new_user()  # a different user now
    assert client.get(f"/uploads/{upload_id}/status").status_code == 404