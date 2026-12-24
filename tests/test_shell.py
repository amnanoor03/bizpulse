from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
PAGES = ["/dashboard", "/upload", "/forecast-page", "/reports-page", "/activity-page", "/profile-page"]


def test_every_app_page_uses_the_shell():
    for path in PAGES:
        html = client.get(path).text
        assert 'id="shell-top"' in html
        first_script = html[html.find("<script"):][:70]
        assert "/static/js/shell.js" in first_script  # loads before the page's own script
        assert "/static/js/shell-phone.js" in html


def test_shell_files_are_served():
    for url in ("/static/js/shell.js", "/static/js/shell-phone.js"):
        assert client.get(url).status_code == 200


def test_shell_lists_all_six_pages_and_logout():
    js = client.get("/static/js/shell.js").text
    for path in PAGES:
        assert path in js
    assert 'id="logout"' in js


def test_shell_links_to_the_home_page():
    assert '/home' in client.get('/static/js/shell.js').text
    assert '/home' in client.get('/static/js/shell-phone.js').text
