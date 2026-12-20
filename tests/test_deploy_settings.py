import uuid

from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

client = TestClient(app)


def new_account() -> tuple[str, dict]:
    email = f"dep_{uuid.uuid4().hex[:8]}@example.com"
    return email, {"business_name": "Deploy Store", "email": email, "password": "Test1234"}


def login_header(email: str) -> tuple[int, str]:
    r = client.post("/auth/login", json={"email": email, "password": "Test1234"})
    return r.status_code, r.headers.get("set-cookie", "")


def test_cookie_is_secure_when_enabled(monkeypatch):
    monkeypatch.setattr(settings, "cookie_secure", True)
    client.cookies.clear()
    email, body = new_account()
    client.post("/auth/register", json=body)
    code, cookie = login_header(email)
    assert code == 200 and "secure" in cookie.lower() and "httponly" in cookie.lower()


def test_cookie_is_not_secure_when_disabled(monkeypatch):
    monkeypatch.setattr(settings, "cookie_secure", False)
    client.cookies.clear()
    email, body = new_account()
    client.post("/auth/register", json=body)
    code, cookie = login_header(email)
    assert code == 200 and "secure" not in cookie.lower() and "httponly" in cookie.lower()


def test_account_stays_unverified_when_auto_verify_is_off(monkeypatch):
    monkeypatch.setattr(settings, "auto_verify_accounts", False)
    client.cookies.clear()
    email, body = new_account()
    assert client.post("/auth/register", json=body).status_code == 201
    code, _ = login_header(email)
    assert code == 403