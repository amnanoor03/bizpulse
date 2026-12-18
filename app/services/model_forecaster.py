from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression

from app.services.forecaster import InsufficientDataError, backtest, seasonal_naive
from app.services.pk_calendar import is_pre_eid, is_public_holiday, is_ramadan

HORIZON = 30  # SRS FR-6: forecast the next 30 days
MIN_HISTORY = 14  # lag_14 needs two weeks of earlier days
MODEL_MIN_TRAIN = 28  # every test window needs at least 14 training rows
BASELINE_NAME = "Seasonal naive (baseline)"

FEATURE_NAMES = [
    "mon", "tue", "wed", "thu", "fri", "sat", "sun",
    "day_of_month", "month", "pre_eid", "ramadan", "holiday",
    "lag_1", "lag_7", "lag_14", "rolling_mean_7",
]

CANDIDATES = {
    "Linear Regression": LinearRegression(),
    "Random Forest": RandomForestRegressor(
        n_estimators=60, min_samples_leaf=2, random_state=42, n_jobs=1
    ),
    "Gradient Boosting": GradientBoostingRegressor(
        n_estimators=150, max_depth=3, random_state=42
    ),
}


def feature_row(day, past: np.ndarray) -> list[float]:
    """Features of one day, built ONLY from the values BEFORE that day (`past`)."""
    if len(past) < MIN_HISTORY:
        raise ValueError(f"At least {MIN_HISTORY} earlier days are needed")
    stamp = pd.Timestamp(day)
    d = stamp.date()
    weekday = [1.0 if stamp.weekday() == k else 0.0 for k in range(7)]
    calendar = [
        float(stamp.day),
        float(stamp.month),
        float(is_pre_eid(d)),
        float(is_ramadan(d)),
        float(is_public_holiday(d)),
    ]
    lags = [float(past[-1]), float(past[-7]), float(past[-14]), float(np.mean(past[-7:]))]
    return weekday + calendar + lags


def training_matrix(series: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    """One row per day (from day 15 on): its features and its real revenue."""
    values = series.to_numpy()
    rows, targets = [], []
    for t in range(MIN_HISTORY, len(series)):
        rows.append(feature_row(series.index[t], values[:t]))  # values[:t] = earlier days only
        targets.append(values[t])
    return np.array(rows), np.array(targets)


def model_forecast(base_model, train: pd.Series, horizon: int) -> np.ndarray:
    """Fit on `train`, then forecast day by day, feeding each prediction back in."""
    model = clone(base_model)
    X, y = training_matrix(train)
    model.fit(X, y)

    history = list(train.to_numpy())
    day = train.index[-1]
    predictions = []
    for _ in range(horizon):
        day = day + pd.Timedelta(days=1)
        x = feature_row(day, np.array(history))
        value = max(float(model.predict([x])[0]), 0.0)  # revenue cannot be negative
        predictions.append(value)
        history.append(value)  # tomorrow's lag features use today's prediction
    return np.array(predictions)


def _model_fn(base_model):
    return lambda train, horizon: model_forecast(base_model, train, horizon)


def _baseline_fn(train: pd.Series, horizon: int) -> np.ndarray:
    return seasonal_naive(train.to_numpy(), horizon)


@dataclass
class ForecastResult:
    model_name: str
    baseline_used: bool
    mae: float
    wmape: float
    baseline_mae: float
    baseline_wmape: float
    folds: int
    test_horizon: int
    scores: dict  # model name -> WMAPE of the candidate models
    dates: list[date]
    predicted: list[float]
    lower: list[float]
    upper: list[float]


def forecast_with_models(series: pd.Series, horizon: int = HORIZON) -> ForecastResult:
    """Test the baseline and the three models, pick the best, forecast the future."""
    # Test on the same horizon we forecast (30 days) whenever the history is long enough
    test_horizon = HORIZON if len(series) >= MODEL_MIN_TRAIN + 4 * HORIZON else 7

    try:
        base_bt = backtest(series, _baseline_fn, test_horizon, min_train=MODEL_MIN_TRAIN)
        models_testable = True
    except InsufficientDataError:
        # very short history: only the baseline can be tested, and the models are skipped
        base_bt = backtest(series, _baseline_fn, test_horizon, min_train=MIN_HISTORY)
        models_testable = False

    scores, results = {}, {}
    if models_testable:
        for name, base_model in CANDIDATES.items():
            bt = backtest(series, _model_fn(base_model), test_horizon, min_train=MODEL_MIN_TRAIN)
            scores[name], results[name] = bt.wmape, bt

    best_name = min(scores, key=scores.get) if scores else None
    baseline_used = best_name is None or scores[best_name] >= base_bt.wmape  # SRS BR-2

    if baseline_used:
        chosen_name, chosen_bt = BASELINE_NAME, base_bt
        predicted = seasonal_naive(series.to_numpy(), horizon)
    else:
        chosen_name, chosen_bt = best_name, results[best_name]
        predicted = model_forecast(CANDIDATES[best_name], series, horizon)

    # Interval from the past errors; it must always contain the point forecast
    q10, q90 = np.percentile(chosen_bt.residuals, [10, 90])
    lower = np.maximum(predicted + min(q10, 0.0), 0.0)
    upper = predicted + max(q90, 0.0)

    last_day = series.index[-1]
    dates = [(last_day + pd.Timedelta(days=i)).date() for i in range(1, horizon + 1)]
    return ForecastResult(
        model_name=chosen_name,
        baseline_used=baseline_used,
        mae=chosen_bt.mae,
        wmape=chosen_bt.wmape,
        baseline_mae=base_bt.mae,
        baseline_wmape=base_bt.wmape,
        folds=chosen_bt.folds,
        test_horizon=test_horizon,
        scores=scores,
        dates=dates,
        predicted=[float(v) for v in predicted],
        lower=[float(v) for v in lower],
        upper=[float(v) for v in upper],
    )