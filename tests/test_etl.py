from pathlib import Path

import pandas as pd
import pytest

from app.services.etl_pipeline import ETLError, run_file, transform

SAMPLE = Path("sample_data")


def make_df(rows):
    return pd.DataFrame(
        rows, columns=["Date", "Product Name", "Quantity Sold", "Unit Price", "Total Revenue"]
    )


def test_clean_file_has_nothing_to_fix():
    r = run_file(SAMPLE / "sales_clean.csv")
    assert r.rows_dropped == 0 and r.duplicates_removed == 0
    assert r.rows_rejected == 0 and r.revenue_mismatches == 0


def test_messy_file_counters():
    r = run_file(SAMPLE / "sales_messy.csv")
    assert r.rows_dropped == 5
    assert r.duplicates_removed == 10
    assert r.rows_rejected == 3
    assert r.revenue_mismatches == 3
    assert len(r.data) == r.rows_read - 5 - 10 - 3


def test_missing_column_is_rejected():
    df = pd.DataFrame({"Date": ["2026-01-01"], "Product Name": ["A"]})
    with pytest.raises(ETLError, match="Missing columns"):
        transform(df)


def test_wrong_file_type_is_rejected(tmp_path):
    bad = tmp_path / "data.txt"
    bad.write_text("hello")
    with pytest.raises(ETLError):
        run_file(bad)


def test_negative_quantity_is_rejected():
    df = make_df([["2026-01-01", "A", -2, 100, -200], ["2026-01-02", "A", 2, 100, 200]])
    r = transform(df)
    assert len(r.data) == 1 and r.rows_rejected == 1


def test_revenue_mismatch_is_flagged_but_kept():
    df = make_df([["2026-01-01", "A", 2, 100, 999]])
    r = transform(df)
    assert r.revenue_mismatches == 1
    assert len(r.data) == 1
    assert float(r.data.loc[0, "Total Revenue"]) == 999  # the uploaded total is kept


def test_dates_can_be_day_first():
    df = make_df([["03/04/2026", "A", 1, 100, 100]])
    assert str(transform(df, dayfirst=True).data.loc[0, "Date"]) == "2026-04-03"
    assert str(transform(df, dayfirst=False).data.loc[0, "Date"]) == "2026-03-04"