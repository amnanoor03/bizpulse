from datetime import date

from fastapi.testclient import TestClient

from app.main import app
from app.services.pk_calendar import upcoming_event

client = TestClient(app)


def test_day_before_a_fixed_holiday():
    e = upcoming_event(date(2026, 12, 24))
    assert e["name"] == "Quaid-e-Azam Day" and e["days"] == 1 and not e["approximate"]


def test_on_the_day_itself():
    e = upcoming_event(date(2026, 12, 25))
    assert e["name"] == "Quaid-e-Azam Day" and e["days"] == 0


def test_eids_are_named_and_marked_approximate():
    e = upcoming_event(date(2026, 3, 20))
    assert e["name"] == "Eid ul-Fitr" and e["days"] == 0 and e["approximate"]
    e = upcoming_event(date(2026, 5, 27))
    assert e["name"] == "Eid ul-Adha" and e["days"] == 0


def test_during_ramadan():
    e = upcoming_event(date(2026, 3, 1))
    assert e["name"] == "Ramadan" and e["ongoing"] and e["date"] == "2026-03-19"


def test_event_endpoint_is_public():
    client.cookies.clear()
    r = client.get("/calendar/next")
    assert r.status_code == 200 and "name" in r.json()


def test_home_page_has_the_event_badge():
    assert 'id="event-badge"' in client.get("/home").text


def test_dates_after_the_table_are_calculated():
    import pytest
    pytest.importorskip("hijridate")
    e = upcoming_event(date(2029, 1, 1))
    assert e["name"] == "Ramadan begins" and e["approximate"] and 5 < e["days"] < 40
