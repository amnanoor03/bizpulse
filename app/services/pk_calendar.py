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