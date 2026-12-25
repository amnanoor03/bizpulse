from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
PAGES = ["/dashboard", "/upload", "/forecast-page", "/reports-page", "/activity-page", "/profile-page"]


def test_voice_script_is_served():
    r = client.get("/static/js/voice.js")
    assert r.status_code == 200 and "SpeechRecognition" in r.text


def test_every_app_page_loads_the_voice_script():
    for path in PAGES:
        assert "/static/js/voice.js" in client.get(path).text


def test_privacy_policy_mentions_voice():
    assert "Voice commands" in client.get("/privacy").text
