"""Evaluation behind "Evaluating Revenue Forecasts for Small Shops: A Project Note".

Run from the BizPulse project folder:  python scripts/evaluate_forecasts.py
It uses the app's own cleaning, features, models and seasonal-naive baseline.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

import numpy as np

from app.services.etl_pipeline import run_file
from app.services.forecaster import build_daily_series, seasonal_naive, wmape
from app.services.model_forecaster import CANDIDATES, HORIZON, model_forecast

SHOPS = {
    "Phone accessories": "sample_data/sales_clean.csv",
    "Pharmacy": "sample_data/sales_pharmacy.csv",
    "Grocery": "sample_data/sales_grocery.csv",
    "Shopping mall": "app/sample/mall_sales.csv",
    "Electronics": "sample_data/sales_electronics.csv",
    "Goldsmith": "sample_data/sales_goldsmith.csv",
    "Clothing": "sample_data/sales_clothing.csv",
}
FOLDS = 4
BASE = "Baseline"


def load(path):
    data = run_file(Path(path)).data
    daily = data.groupby("Date")["Total Revenue"].sum()
    return build_daily_series([(day, float(v)) for day, v in daily.items()])


def fold_predictions(series):
    """{method: [(actual, predicted) for each test window, oldest first]}"""
    out = {name: [] for name in [BASE, *CANDIDATES]}
    for k in range(FOLDS, 0, -1):
        cut = len(series) - k * HORIZON
        train, actual = series.iloc[:cut], series.iloc[cut : cut + HORIZON].to_numpy()
        out[BASE].append((actual, seasonal_naive(train.to_numpy(), HORIZON)))
        for name, model in CANDIDATES.items():
            out[name].append((actual, model_forecast(model, train, HORIZON)))
    return out


def accuracy(windows):
    actual = np.concatenate([a for a, _ in windows])
    predicted = np.concatenate([p for _, p in windows])
    return 100 - wmape(actual, predicted)


def choose(folds, use):
    """The app's rule: the best model, but only if it beats the baseline."""
    scores = {name: accuracy([w[i] for i in use]) for name, w in folds.items()}
    best = max(CANDIDATES, key=scores.get)
    return best if scores[best] > scores[BASE] else BASE


for shop, path in SHOPS.items():
    s = load(path)
    folds = fold_predictions(s)
    every = range(FOLDS)
    print(f"\n{shop}: {len(s)} days, {s.index[0].date()} to {s.index[-1].date()}")
    top = s.sort_values(ascending=False).iloc[: round(len(s) * 0.1)].sum() / s.sum() * 100
    print(f"  day-to-day variation {s.std() / s.mean():.2f}, busiest tenth of days {top:.0f}% of revenue")
    for name, w in folds.items():
        print(f"  {name:18s} all {accuracy(w):5.1f} | windows", [round(accuracy([x]), 1) for x in w])
    picked = choose(folds, every)

    # Check 1: choose on the three older windows, score on the newest one
    early = choose(folds, range(FOLDS - 1))
    last = FOLDS - 1
    print(f"  chosen on all windows: {picked}")
    print(f"  check 1: chosen on windows 1-3: {early}, window 4 accuracy "
          f"{accuracy([folds[early][last]]):.1f}, baseline {accuracy([folds[BASE][last]]):.1f}")

    # Check 2: band from the other three windows' errors, coverage on the window left out
    inside = total = 0
    for i in every:
        errors = np.concatenate([a - p for j, (a, p) in enumerate(folds[picked]) if j != i])
        q10, q90 = np.percentile(errors, [10, 90])
        a, p = folds[picked][i]
        low, high = np.maximum(p + min(q10, 0), 0), p + max(q90, 0)
        inside += int(((a >= low) & (a <= high)).sum())
        total += len(a)
    print(f"  check 2: {inside}/{total} days inside the 80% band ({inside / total * 100:.0f}%)")

    # Error of the 30-day total, which is what an owner plans with
    miss = [abs(a.sum() - p.sum()) / a.sum() * 100 for a, p in folds[picked]]
    miss_b = [abs(a.sum() - p.sum()) / a.sum() * 100 for a, p in folds[BASE]]
    print(f"  30-day total: average miss {np.mean(miss):.1f}%, baseline {np.mean(miss_b):.1f}%")
