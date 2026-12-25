from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_dashboard_script_handles_the_refresh_limit_and_long_names():
    js = client.get("/static/js/dashboard.js").text
    assert "automargin" in js
    assert "429" in js
