from datetime import date, timedelta

import numpy as np
import pytest

from app.services.forecaster import (
    InsufficientDataError,
    backtest,
    build_daily_series,
    mae,
    seasonal_naive,
    wmape,
)

START = date(2026, 1, 1)
WEEK = [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0]


def rows_for(values, skip=()):
    return [(START + timedelta(days=i), v) for i, v in enumerate(values) if i not in skip]


def test_missing_days_are_filled_with_zero():
    values = WEEK * 6  # 42 days
    series = build_daily_series(rows_for(values, skip={5}))
    assert len(series) == 42
    assert series.iloc[5] == 0.0
    assert series.iloc[6] == values[6]


def test_too_little_history_is_rejected():
    with pytest.raises(InsufficientDataError):
        build_daily_series([])
    with pytest.raises(InsufficientDataError):
        build_daily_series(rows_for(WEEK))  # only 7 days
    # 40 days long but sales on only 5 of them
    with pytest.raises(InsufficientDataError):
        build_daily_series(rows_for([5.0] * 40, skip=set(range(1, 36))))


def test_seasonal_naive_repeats_the_last_week():
    history = np.arange(1, 15, dtype=float)  # 1..14, the last week is 8..14
    assert list(seasonal_naive(history, 7)) == [8, 9, 10, 11, 12, 13, 14]


def test_seasonal_naive_wraps_around_for_longer_horizons():
    history = np.arange(1, 15, dtype=float)
    assert list(seasonal_naive(history, 10)) == [8, 9, 10, 11, 12, 13, 14, 8, 9, 10]


def test_error_measures_match_hand_calculation():
    actual = np.array([100.0, 100.0])
    predicted = np.array([90.0, 110.0])
    assert mae(actual, predicted) == pytest.approx(10.0)
    assert wmape(actual, predicted) == pytest.approx(10.0)  # 20 missed out of 200


def test_baseline_is_perfect_on_a_perfectly_weekly_series():
    series = build_daily_series(rows_for(WEEK * 8))  # 56 days
    result = backtest(series, lambda train, h: seasonal_naive(train.to_numpy(), h))
    assert result.mae == pytest.approx(0.0)
    assert result.wmape == pytest.approx(0.0)
    assert result.folds == 4


def test_backtest_gives_one_residual_per_tested_day():
    series = build_daily_series(rows_for(WEEK * 8))
    result = backtest(series, lambda train, h: seasonal_naive(train.to_numpy(), h))
    assert len(result.residuals) == 4 * 7