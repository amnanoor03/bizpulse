import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.database import SessionLocal
from app.main import app
from app.models.user import User

client = TestClient(app)

SHOP = (
    "Date,Product Name,Quantity Sold,Unit Price,Total Revenue\n"
    "2026-01-01,SecretWidget,1,98765,98765\n"
    "2026-01-02,SecretWidget,2,98765,197530\n"
).encode()


def make_user(role: str = "owner") -> str:
    client.cookies.clear()
    email = f"adm_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/auth/register", json={"business_name": "Adm Shop", "email": email, "password": "Test1234"})
    if role != "owner":
        db = SessionLocal()
        try:
            user = db.scalar(select(User).where(User.email == email))
            user.role = role
            db.commit()
        finally:
            db.close()
    client.post("/auth/login", json={"email": email, "password": "Test1234"})
    return email


def user_id_of(email: str) -> str:
    db = SessionLocal()
    try:
        return str(db.scalar(select(User).where(User.email == email)).user_id)
    finally:
        db.close()


def test_admin_routes_need_login():
    client.cookies.clear()
    assert client.get("/admin/overview").status_code == 401


def test_a_normal_user_is_refused():
    make_user()
    for url in ("/admin/overview", "/admin/users", "/admin/failures"):
        assert client.get(url).status_code == 403


def test_admin_sees_counts_but_never_sales_data():
    owner = make_user()
    client.post("/uploads", files={"file": ("a.csv", SHOP, "text/csv")})
    make_user("admin")
    text = client.get("/admin/users").text
    assert owner in text and "SecretWidget" not in text and "98765" not in text
    assert "password" not in text.lower()
    row = [u for u in client.get("/admin/users").json() if u["email"] == owner][0]
    assert row["sales_rows"] == 2 and row["uploads"] == 1
    assert client.get("/admin/overview").json()["sales_rows"] >= 2


def test_admin_can_deactivate_and_reactivate_an_account():
    owner = make_user()
    uid = user_id_of(owner)
    make_user("admin")
    r = client.post(f"/admin/users/{uid}/active", json={"active": False})
    assert r.status_code == 200 and r.json()["is_active"] is False
    client.cookies.clear()
    assert client.post("/auth/login", json={"email": owner, "password": "Test1234"}).status_code == 403
    make_user("admin")
    assert client.post(f"/admin/users/{uid}/active", json={"active": True}).status_code == 200
    client.cookies.clear()
    assert client.post("/auth/login", json={"email": owner, "password": "Test1234"}).status_code == 200


def test_admin_accounts_cannot_be_deactivated_here():
    other_admin = make_user("admin")
    other_id = user_id_of(other_admin)
    me = make_user("admin")
    assert client.post(f"/admin/users/{other_id}/active", json={"active": False}).status_code == 400
    assert client.post(f"/admin/users/{user_id_of(me)}/active", json={"active": False}).status_code == 400


def test_demo_accounts_are_not_listed():
    demo = make_user("demo")
    make_user("admin")
    emails = [u["email"] for u in client.get("/admin/users").json()]
    assert demo not in emails
    assert client.get("/admin/overview").json()["demo_accounts"] >= 1


def test_account_me_reports_the_role_and_the_page_is_served():
    make_user()
    assert client.get("/account/me").json()["role"] == "owner"
    page = client.get("/admin-page")
    assert page.status_code == 200 and "Overview" in page.text
    assert client.get("/static/js/admin.js").status_code == 200


def test_admins_are_listed_first():
    make_user("admin")
    users = client.get("/admin/users").json()
    assert users[0]["role"] == "admin"


def test_admins_are_listed_first():
    make_user("admin")
    users = client.get("/admin/users").json()
    assert users[0]["role"] == "admin"
