from dataclasses import dataclass

import numpy as np
import pandas as pd

MIN_SPAN_DAYS = 30  # SRS FR-6: at least 30 calendar days of history
MIN_DAYS_WITH_SALES = 20  # ... with at least 20 days that contain sales
SEASON = 7  # sales repeat weekly


class InsufficientDataError(Exception):
    """Not enough history to forecast (SRS FR-6, BR-1)."""


def build_daily_series(rows: list[tuple]) -> pd.Series:
    """Turn (date, revenue) pairs into one value per calendar day; missing days = 0."""
    if not rows:
        raise InsufficientDataError("There is no sales data yet.")
    sparse = pd.Series({pd.Timestamp(day): revenue for day, revenue in rows}).sort_index()
    days = pd.date_range(sparse.index.min(), sparse.index.max(), freq="D")
    series = sparse.reindex(days, fill_value=0.0).astype(float)

    days_with_sales = int((series > 0).sum())
    if len(series) < MIN_SPAN_DAYS or days_with_sales < MIN_DAYS_WITH_SALES:
        raise InsufficientDataError(
            f"A forecast needs at least {MIN_SPAN_DAYS} days of history with sales on at "
            f"least {MIN_DAYS_WITH_SALES} of them. You have {len(series)} days, "
            f"{days_with_sales} with sales."
        )
    return series


def seasonal_naive(history: np.ndarray, horizon: int, season: int = SEASON) -> np.ndarray:
    """Baseline: each future day gets the value of the same weekday one week earlier."""
    last_season = history[-season:]
    repeats = int(np.ceil(horizon / season))
    return np.tile(last_season, repeats)[:horizon]


def mae(actual: np.ndarray, predicted: np.ndarray) -> float:
    """Mean absolute error: the average miss, in rupees."""
    return float(np.mean(np.abs(actual - predicted)))


def wmape(actual: np.ndarray, predicted: np.ndarray) -> float:
    """Weighted mean absolute percentage error: total miss as a percent of total sales."""
    total = float(np.sum(np.abs(actual)))
    if total == 0:
        return float("nan")
    return float(np.sum(np.abs(actual - predicted)) / total * 100)


@dataclass
class BacktestResult:
    mae: float
    wmape: float
    residuals: np.ndarray  # actual - predicted, all test windows together
    folds: int


def backtest(
    series: pd.Series,
    forecast_fn,
    horizon: int = 7,
    max_folds: int = 4,
    min_train: int = 14,
) -> BacktestResult:
    """Rolling-origin test: repeatedly hide the last days, forecast them, compare.

    forecast_fn(train_series, horizon) must return `horizon` predicted values.
    The training part always grows and always lies BEFORE the days being tested.
    """
    folds = min(max_folds, (len(series) - min_train) // horizon)
    if folds < 1:
        raise InsufficientDataError("Not enough history to test the forecast.")

    actuals, predictions = [], []
    for k in range(folds, 0, -1):
        cut = len(series) - k * horizon
        train = series.iloc[:cut]
        actuals.append(series.iloc[cut : cut + horizon].to_numpy())
        predictions.append(np.asarray(forecast_fn(train, horizon), dtype=float))

    actual = np.concatenate(actuals)
    predicted = np.concatenate(predictions)
    return BacktestResult(
        mae=mae(actual, predicted),
        wmape=wmape(actual, predicted),
        residuals=actual - predicted,
        folds=folds,
    )