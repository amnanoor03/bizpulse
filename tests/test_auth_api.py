import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def new_email() -> str:
    """A fresh email for every test run, so tests never collide."""
    return f"test_{uuid.uuid4().hex[:8]}@example.com"


def register(email: str, password: str = "Test1234"):
    return client.post(
        "/auth/register",
        json={"business_name": "Test Store", "email": email, "password": password},
    )


def test_register_success():
    assert register(new_email()).status_code == 201


def test_register_duplicate_email():
    email = new_email()
    register(email)
    assert register(email).status_code == 409


def test_register_weak_password():
    assert register(new_email(), "abc").status_code == 422


def test_login_success_sets_httponly_cookie():
    email = new_email()
    register(email)
    r = client.post("/auth/login", json={"email": email, "password": "Test1234"})
    assert r.status_code == 200
    assert "httponly" in r.headers["set-cookie"].lower()


def test_login_wrong_password():
    email = new_email()
    register(email)
    r = client.post("/auth/login", json={"email": email, "password": "Wrong123"})
    assert r.status_code == 401


def test_lockout_after_three_failures():
    email = new_email()
    register(email)
    for _ in range(3):
        client.post("/auth/login", json={"email": email, "password": "Wrong123"})
    r = client.post("/auth/login", json={"email": email, "password": "Test1234"})
    assert r.status_code == 423