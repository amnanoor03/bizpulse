import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_login_page_is_served():
    r = client.get("/")
    assert r.status_code == 200
    assert "BizPulse" in r.text


def test_static_files_are_served():
    assert client.get("/static/css/style.css").status_code == 200
    assert client.get("/static/js/login.js").status_code == 200


def test_logout_removes_access():
    client.cookies.clear()
    email = f"out_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/auth/register",
        json={"business_name": "Out Store", "email": email, "password": "Test1234"},
    )
    client.post("/auth/login", json={"email": email, "password": "Test1234"})
    assert client.get("/auth/me").status_code == 200
    assert client.post("/auth/logout").status_code == 200
    assert client.get("/auth/me").status_code == 401

def test_dashboard_page_and_script_are_served():
    r = client.get("/dashboard")
    assert r.status_code == 200
    assert "Monthly revenue trend" in r.text
    assert client.get("/static/js/dashboard.js").status_code == 200