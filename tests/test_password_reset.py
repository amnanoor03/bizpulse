import uuid
from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.database import SessionLocal
from app.main import app
from app.models.user import User, utcnow
from app.services import reset_tokens

client = TestClient(app)


@pytest.fixture
def sent(monkeypatch):
    box = []
    monkeypatch.setattr(
        "app.services.email_service.send_reset_email",
        lambda to, link: box.append((to, link)) or True,
    )
    return box


def make_user(password="Test1234"):
    client.cookies.clear()
    email = f"rst_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/auth/register", json={"business_name": "Reset Shop", "email": email, "password": password})
    return email


def change_user(email, **fields):
    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.email == email))
        for name, value in fields.items():
            setattr(user, name, value)
        db.commit()
    finally:
        db.close()


def token_from(link):
    return parse_qs(urlparse(link).query)["token"][0]


def login(email, password):
    client.cookies.clear()
    return client.post("/auth/login", json={"email": email, "password": password}).status_code


def test_unknown_email_gets_the_same_answer_and_no_email(sent):
    known = client.post("/auth/forgot", json={"email": make_user()})
    unknown = client.post("/auth/forgot", json={"email": "nobody_xyz@example.com"})
    assert known.status_code == unknown.status_code == 200
    assert known.json() == unknown.json()
    assert len(sent) == 1


def test_the_link_resets_the_password_once(sent):
    email = make_user()
    client.post("/auth/forgot", json={"email": email})
    to, link = sent[0]
    assert to == email and "/reset-password?token=" in link
    token = token_from(link)
    ok = client.post("/auth/reset", json={"token": token, "new_password": "Brandnew77"})
    assert ok.status_code == 200
    assert login(email, "Brandnew77") == 200
    assert login(email, "Test1234") == 401
    again = client.post("/auth/reset", json={"token": token, "new_password": "Another88x"})
    assert again.status_code == 400


def test_bad_token_and_weak_password_are_refused():
    assert client.post("/auth/reset", json={"token": "garbage", "new_password": "Brandnew77"}).status_code == 400
    assert client.post("/auth/reset", json={"token": "x", "new_password": "nonumbers"}).status_code == 422


def test_an_expired_link_is_refused():
    email = make_user()
    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.email == email))
        token = reset_tokens.make_reset_token(user, minutes=-5)
    finally:
        db.close()
    assert client.post("/auth/reset", json={"token": token, "new_password": "Brandnew77"}).status_code == 400


def test_a_login_token_cannot_be_used_as_a_reset_token():
    email = make_user()
    client.post("/auth/login", json={"email": email, "password": "Test1234"})
    cookie = client.cookies.get("access_token")
    assert client.post("/auth/reset", json={"token": cookie, "new_password": "Brandnew77"}).status_code == 400


def test_a_reset_also_clears_an_account_lock(sent):
    email = make_user()
    change_user(email, locked_until=utcnow() + timedelta(minutes=10))
    client.post("/auth/forgot", json={"email": email})
    token = token_from(sent[0][1])
    assert client.post("/auth/reset", json={"token": token, "new_password": "Brandnew77"}).status_code == 200
    assert login(email, "Brandnew77") == 200


def test_only_three_emails_are_sent_per_hour(sent):
    email = make_user()
    for _ in range(5):
        client.post("/auth/forgot", json={"email": email})
    assert len(sent) == 3


def test_demo_and_inactive_accounts_get_no_email(sent):
    demo = make_user()
    change_user(demo, role="demo")
    client.post("/auth/forgot", json={"email": demo})
    off = make_user()
    change_user(off, is_active=False)
    client.post("/auth/forgot", json={"email": off})
    assert sent == []


def test_pages_and_links_exist():
    assert "Forgot password" in client.get("/forgot-password").text
    assert "Choose a new password" in client.get("/reset-password").text
    assert "/forgot-password" in client.get("/").text
    assert "Password reset emails" in client.get("/privacy").text
