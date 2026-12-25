"""Anomaly alerts (SRS FR-14): days whose sales are far from a normal day of the same weekday."""
from datetime import date, timedelta
from statistics import median

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.sales_record import SalesRecord

LOOKBACK_WEEKS = 8  # compare with the same weekday in the last 8 weeks
MIN_SAME_WEEKDAYS = 5  # need at least this many past days to judge
RECENT_DAYS = 30  # only the latest days of the data are checked
MIN_CHANGE = 0.40  # at least 40% away from normal
Z_LIMIT = 3.5  # and a clear outlier (robust z-score)
MAX_ALERTS = 5


def _pkr(value: float) -> str:
    return "PKR " + f"{round(value):,}"


def detect_anomalies(daily: dict) -> list[dict]:
    """daily: {date: revenue}. Returns the unusual days among the latest RECENT_DAYS."""
    if not daily:
        return []
    first, last = min(daily), max(daily)
    series = {
        first + timedelta(days=i): daily.get(first + timedelta(days=i), 0.0)
        for i in range((last - first).days + 1)
    }
    alerts = []
    for day in sorted(series)[-RECENT_DAYS:]:
        history = [
            series[day - timedelta(weeks=w)]
            for w in range(1, LOOKBACK_WEEKS + 1)
            if (day - timedelta(weeks=w)) in series
        ]
        if len(history) < MIN_SAME_WEEKDAYS:
            continue
        base = median(history)
        if base <= 0:  # a day the shop is normally closed
            continue
        value = series[day]
        change = (value - base) / base
        if abs(change) < MIN_CHANGE:
            continue
        mad = median(abs(h - base) for h in history)
        if mad > 0 and abs(0.6745 * (value - base) / mad) < Z_LIMIT:
            continue
        kind = "drop" if change < 0 else "spike"
        name = day.strftime("%A")
        word = "below" if change < 0 else "above"
        alerts.append(
            {
                "date": day.isoformat(),
                "weekday": name,
                "kind": kind,
                "change_percent": round(change * 100, 1),
                "revenue": round(value, 2),
                "expected": round(base, 2),
                "text": (
                    f"{name} {day.strftime('%d %b')}: sales were {abs(change) * 100:.0f}% {word} "
                    f"a normal {name} ({_pkr(value)} against about {_pkr(base)})."
                ),
            }
        )
    alerts.sort(key=lambda a: abs(a["change_percent"]), reverse=True)
    alerts = alerts[:MAX_ALERTS]
    alerts.sort(key=lambda a: a["date"], reverse=True)
    return alerts


class AnomalyService:
    def __init__(self, db: Session):
        self.db = db

    def for_user(self, user_id) -> dict:
        rows = self.db.execute(
            select(SalesRecord.sale_date, func.sum(SalesRecord.total_revenue))
            .where(SalesRecord.user_id == user_id)
            .group_by(SalesRecord.sale_date)
        ).all()
        daily = {r[0]: float(r[1]) for r in rows}
        return {
            "alerts": detect_anomalies(daily),
            "checked_through": max(daily).isoformat() if daily else None,
        }
