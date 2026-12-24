"""Pakistan calendar flags for the forecast (SRS FR-6).

The Eid and Ramadan dates are APPROXIMATE. They come from the expected Islamic calendar,
and Pakistan's moon sighting can move each one by a day. Dates outside 2025-2027 get no
flags, so extend this table every year (or load official dates).
"""
from datetime import date

PRE_EID_DAYS = 5  # the shopping rush: Eid day and the 5 days before it

EID_DAYS = [
    date(2025, 3, 31), date(2025, 6, 7),
    date(2026, 3, 20), date(2026, 5, 27),
    date(2027, 3, 10), date(2027, 5, 17),
]

RAMADAN_PERIODS = [
    (date(2025, 3, 2), date(2025, 3, 30)),
    (date(2026, 2, 18), date(2026, 3, 19)),
    (date(2027, 2, 8), date(2027, 3, 9)),
]

# (month, day): Pakistan Day, Labour Day, Independence Day, Quaid-e-Azam Day
FIXED_HOLIDAYS = {(3, 23), (5, 1), (8, 14), (12, 25)}


def is_pre_eid(day: date) -> bool:
    """True on Eid day and the days just before it."""
    return any(0 <= (eid - day).days <= PRE_EID_DAYS for eid in EID_DAYS)


def is_ramadan(day: date) -> bool:
    return any(start <= day <= end for start, end in RAMADAN_PERIODS)


def is_public_holiday(day: date) -> bool:
    return (day.month, day.day) in FIXED_HOLIDAYS

# ---- The next event, for the badge on the home page ----
from datetime import datetime, timedelta, timezone

_FIXED_NAMES = {
    (3, 23): "Pakistan Day",
    (5, 1): "Labour Day",
    (8, 14): "Independence Day",
    (12, 25): "Quaid-e-Azam Day",
}


def _eid_name(eid: date) -> str:
    """The earlier Eid of a year is Eid ul-Fitr, the later one Eid ul-Adha."""
    if eid in _EID_LABELS:
        return _EID_LABELS[eid]
    same_year = sorted(d for d in EID_DAYS if d.year == eid.year)
    return "Eid ul-Fitr" if eid == same_year[0] else "Eid ul-Adha"


def pakistan_today() -> date:
    """Today's date in Pakistan (UTC+5), whatever time zone the server uses."""
    return datetime.now(timezone(timedelta(hours=5))).date()


def _event(day: date, name: str, today: date, approximate: bool, ongoing: bool = False) -> dict:
    return {
        "name": name,
        "date": day.isoformat(),
        "days": (day - today).days,
        "ongoing": ongoing,
        "approximate": approximate,
    }


def upcoming_event(today: date | None = None) -> dict:
    """Today's event, or Ramadan if it is on, or the nearest event ahead."""
    today = today or pakistan_today()
    events = []
    for year in (today.year, today.year + 1):
        for (month, day), name in _FIXED_NAMES.items():
            events.append((date(year, month, day), name, False))
    for eid in EID_DAYS:
        events.append((eid, _eid_name(eid), True))
    for start, _end in RAMADAN_PERIODS:
        events.append((start, "Ramadan begins", True))

    coming = sorted(e for e in events if e[0] >= today)
    if coming and coming[0][0] == today:
        return _event(coming[0][0], coming[0][1], today, coming[0][2])
    for start, end in RAMADAN_PERIODS:
        if start <= today <= end:
            return _event(end, "Ramadan", today, True, ongoing=True)
    day, name, approximate = coming[0]
    return _event(day, name, today, approximate)



# ---- Islamic dates after the table (2028 onwards), calculated ----
# The Umm al-Qura calendar can run a day ahead of Pakistan's moon sighting, so these are
# approximate too. The table above stays the source for 2025-2027.
_EID_LABELS: dict = {}


def _extend_islamic_dates(first_hijri_year: int = 1449, last_hijri_year: int = 1462) -> None:
    try:
        from hijridate import Hijri
    except ImportError:
        return  # package not installed: only the table is used
    for hy in range(first_hijri_year, last_hijri_year + 1):
        try:
            ramadan_start = Hijri(hy, 9, 1).to_gregorian()
            fitr = Hijri(hy, 10, 1).to_gregorian()
            adha = Hijri(hy, 12, 10).to_gregorian()
        except (OverflowError, ValueError):
            continue
        for day, name in ((fitr, "Eid ul-Fitr"), (adha, "Eid ul-Adha")):
            if day.year >= 2028 and day not in EID_DAYS:
                EID_DAYS.append(day)
                _EID_LABELS[day] = name
        if ramadan_start.year >= 2028:
            RAMADAN_PERIODS.append((ramadan_start, fitr - timedelta(days=1)))


_extend_islamic_dates()
