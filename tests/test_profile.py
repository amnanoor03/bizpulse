import uuid
from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.main import app
from app.routers.profile import _safe_cell

client = TestClient(app)
WEEK = [10, 20, 30, 40, 50, 60, 70]

SECRET_CSV = (
    "Date,Product Name,Quantity Sold,Unit Price,Total Revenue\n"
    "2026-01-01,SecretWidget,1,98765,98765\n"
    "2026-01-02,SecretWidget,2,98765,197530\n"
).encode()


def csv_for(days: int, start: date) -> bytes:
    lines = ["Date,Product Name,Quantity Sold,Unit Price,Total Revenue"]
    for i in range(days):
        value = WEEK[(start + timedelta(days=i)).weekday()]
        lines.append(f"{start + timedelta(days=i)},A,1,{value},{value}")
    return ("\n".join(lines) + "\n").encode()


def login_new_user(password: str = "Test1234") -> str:
    client.cookies.clear()
    email = f"acc_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/auth/register",
        json={"business_name": "Acc Store", "email": email, "password": password},
    )
    client.post("/auth/login", json={"email": email, "password": password})
    return email


def test_account_routes_require_login():
    client.cookies.clear()
    assert client.get("/account/me").status_code == 401
    assert client.get("/account/export").status_code == 401
    assert client.put("/account/profile", json={"business_name": "X"}).status_code == 401
    assert client.post("/account/delete", json={"password": "x"}).status_code == 401


def test_profile_page_and_script_are_served():
    r = client.get("/profile-page")
    assert r.status_code == 200 and "Delete my account" in r.text
    assert client.get("/static/js/profile.js").status_code == 200


def test_business_name_can_be_changed():
    login_new_user()
    r = client.put("/account/profile", json={"business_name": "  New Name  "})
    assert r.status_code == 200
    assert client.get("/account/me").json()["business_name"] == "New Name"
    assert client.get("/auth/me").json()["business_name"] == "New Name"


def test_password_change_needs_the_old_password():
    email = login_new_user()
    wrong = client.post(
        "/account/password", json={"current_password": "Wrong1234", "new_password": "Newpass99"}
    )
    assert wrong.status_code == 400
    weak = client.post(
        "/account/password", json={"current_password": "Test1234", "new_password": "nonumbers"}
    )
    assert weak.status_code == 422
    ok = client.post(
        "/account/password", json={"current_password": "Test1234", "new_password": "Newpass99"}
    )
    assert ok.status_code == 200

    client.cookies.clear()
    assert client.post("/auth/login", json={"email": email, "password": "Test1234"}).status_code == 401
    assert client.post("/auth/login", json={"email": email, "password": "Newpass99"}).status_code == 200


def test_export_contains_only_own_data():
    login_new_user()
    client.post("/uploads", files={"file": ("a.csv", SECRET_CSV, "text/csv")})
    r = client.get("/account/export")
    assert r.status_code == 200
    assert "text/csv" in r.headers["content-type"]
    assert "attachment" in r.headers["content-disposition"]
    assert "SecretWidget" in r.text and "98765" in r.text

    login_new_user()  # a different user
    other = client.get("/account/export").text
    assert "SecretWidget" not in other
    assert other.lstrip("\ufeff").startswith("date,product,quantity")


def test_export_blocks_spreadsheet_formulas():
    assert _safe_cell("=1+1") == "'=1+1"
    assert _safe_cell("+cmd") == "'+cmd"
    assert _safe_cell("-5") == "'-5"
    assert _safe_cell("@SUM(A1)") == "'@SUM(A1)"
    assert _safe_cell("Normal product") == "Normal product"


def test_account_actions_are_logged():
    login_new_user()
    client.put("/account/profile", json={"business_name": "Logged"})
    client.get("/account/export")
    types = [e["event_type"] for e in client.get("/activity").json()]
    assert "profile_updated" in types and "data_exported" in types


def test_delete_account_removes_everything():
    email = login_new_user()
    client.post("/uploads", files={"file": ("s.csv", csv_for(60, date(2026, 1, 1)), "text/csv")})
    client.post("/reports")

    assert client.post("/account/delete", json={"password": "Wrong1234"}).status_code == 400
    assert client.get("/account/me").status_code == 200  # still there

    assert client.post("/account/delete", json={"password": "Test1234"}).status_code == 200
    assert client.get("/account/me").status_code == 401
    assert client.post("/auth/login", json={"email": email, "password": "Test1234"}).status_code == 401

    # the email is free again, which proves the user row is gone
    again = client.post(
        "/auth/register",
        json={"business_name": "Back", "email": email, "password": "Test1234"},
    )
    assert again.status_code == 201
