from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_home_page_is_public_and_has_the_welcome_line():
    client.cookies.clear()
    r = client.get("/home")
    assert r.status_code == 200
    assert "Welcome to BizPulse" in r.text
    assert "Know your sales" in r.text
    assert 'href="/privacy"' in r.text


def test_home_page_does_not_advertise_the_university():
    text = client.get("/home").text
    assert "Islamia" not in text and "FYP" not in text


def test_privacy_page_is_public():
    client.cookies.clear()
    r = client.get("/privacy")
    assert r.status_code == 200
    assert "Privacy Policy" in r.text and "delete your account" in r.text


def test_landing_assets_are_served():
    assert client.get("/static/css/home.css").status_code == 200
    assert client.get("/static/js/home.js").status_code == 200
    assert client.get("/static/img/logo.svg").status_code == 200


def test_login_page_links_back_to_home():
    assert 'href="/home"' in client.get('/').text


def test_home_headline_has_a_changing_word():
    assert 'id="rw"' in client.get('/home').text


def test_login_motion_styles_are_served():
    assert 'lb-draw' in client.get('/static/css/style.css').text
