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


def test_voice_script_stays_on_across_pages_and_answers_questions():
    js = client.get("/static/js/voice.js").text
    assert "sessionStorage" in js and "continuous = true" in js
    assert "/dashboard/kpis" in js and "/dashboard/alerts" in js and "/insights/latest" in js


def test_privacy_policy_explains_hands_free_listening():
    assert "keeps listening" in client.get("/privacy").text


def test_voice_can_be_interrupted_while_it_speaks():
    js = client.get("/static/js/voice.js").text
    assert "stopSpeaking" in js and "quietUntil" in js and "isStop" in js


def test_voice_says_what_it_is_opening():
    assert 'say("Opening the "' in client.get("/static/js/voice.js").text


def test_voice_understands_revenue_and_misheard_insight():
    js = client.get("/static/js/voice.js").text
    assert '"in sight"' in js and '["revenue"' in js


def test_voice_reads_in_short_pieces_and_hears_stop_at_once():
    js = client.get("/static/js/voice.js").text
    assert "lastStopAt" in js and "interimResults = true" in js and "function next()" in js
