from datetime import date, timedelta

import numpy as np
import pytest

from app.services.forecaster import build_daily_series
from app.services.model_forecaster import (
    FEATURE_NAMES,
    feature_row,
    forecast_with_models,
    training_matrix,
)
from app.services.pk_calendar import is_pre_eid, is_public_holiday, is_ramadan

START = date(2026, 1, 1)
WEEK = [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0]


def series_from(values):
    return build_daily_series([(START + timedelta(days=i), v) for i, v in enumerate(values)])


@pytest.fixture(scope="module")
def trend_result():
    """A weekly pattern that also grows by 5 a day, so the baseline must fall behind."""
    values = [WEEK[i % 7] + 5 * i for i in range(84)]
    series = series_from(values)
    return series, forecast_with_models(series, horizon=7)


def test_calendar_flags():
    assert is_pre_eid(date(2026, 3, 18))  # 2 days before Eid
    assert not is_pre_eid(date(2026, 3, 26))
    assert is_ramadan(date(2026, 3, 1))
    assert not is_ramadan(date(2026, 1, 15))
    assert is_public_holiday(date(2026, 8, 14))
    assert not is_public_holiday(date(2026, 8, 15))


def test_feature_row_values():
    past = np.arange(1, 21, dtype=float)  # 1..20
    row = dict(zip(FEATURE_NAMES, feature_row(date(2026, 1, 10), past)))  # a Saturday
    assert len(FEATURE_NAMES) == 16
    assert row["sat"] == 1.0 and row["mon"] == 0.0 and row["sun"] == 0.0
    assert row["day_of_month"] == 10 and row["month"] == 1
    assert row["lag_1"] == 20 and row["lag_7"] == 14 and row["lag_14"] == 7
    assert row["rolling_mean_7"] == pytest.approx(17.0)  # mean of 14..20


def test_feature_row_needs_two_weeks_of_history():
    with pytest.raises(ValueError):
        feature_row(date(2026, 1, 20), np.ones(10))


def test_training_matrix_never_uses_the_future():
    series = series_from(WEEK * 6)  # 42 days
    X1, y1 = training_matrix(series)
    assert X1.shape == (42 - 14, 16)

    changed = series.copy()
    changed.iloc[-1] = 9999.0  # change only the very last day
    X2, y2 = training_matrix(changed)
    assert np.array_equal(X1, X2)  # no feature moved: nothing reads a later day
    assert y1[-1] != y2[-1]  # only the target of that last day changed


def test_perfect_weekly_series_keeps_the_baseline():
    result = forecast_with_models(series_from(WEEK * 12), horizon=7)  # 84 days
    assert result.baseline_used is True
    assert result.wmape == pytest.approx(0.0)
    assert result.predicted == pytest.approx(WEEK)


def test_trend_is_learned_by_a_model(trend_result):
    series, result = trend_result
    assert result.baseline_used is False
    assert result.wmape < result.baseline_wmape
    assert result.predicted[0] == pytest.approx(430.0, rel=0.15)  # 10 + 5 * 84


def test_interval_contains_the_forecast_and_is_not_negative(trend_result):
    series, result = trend_result
    for low, mid, high in zip(result.lower, result.predicted, result.upper):
        assert 0.0 <= low <= mid <= high


def test_forecast_dates_follow_the_history(trend_result):
    series, result = trend_result
    assert len(result.dates) == 7
    assert result.dates[0] == series.index[-1].date() + timedelta(days=1)