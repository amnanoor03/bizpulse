from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from app.services.column_matcher import apply_mapping, match_columns

REQUIRED_COLUMNS = ["Date", "Product Name", "Quantity Sold", "Unit Price", "Total Revenue"]


class ETLError(Exception):
    """Raised when a file cannot be processed (SRS FR-3 / FR-4 error cases)."""


@dataclass
class ETLResult:
    """The clean data plus counters for the etl_runs table (SRS FR-4)."""

    data: pd.DataFrame
    rows_read: int
    rows_dropped: int  # rows with more than 50% missing values
    duplicates_removed: int
    rows_rejected: int  # bad date, or negative / non-numeric quantity or price
    revenue_mismatches: int  # uploaded total differs from quantity x price by > 1%
    column_matches: dict | None = None  # uploaded column used for each renamed field


def extract(file_path: Path) -> pd.DataFrame:
    """Read a .csv or .xlsx file into a table."""
    suffix = file_path.suffix.lower()
    try:
        if suffix == ".csv":
            return pd.read_csv(file_path)
        if suffix == ".xlsx":
            return pd.read_excel(file_path, engine="openpyxl")
    except Exception as exc:  # corrupt or unreadable file
        raise ETLError(f"File could not be read: {exc}") from exc
    raise ETLError("Only .csv and .xlsx files are accepted")


def transform(df: pd.DataFrame, dayfirst: bool = False) -> ETLResult:
    """Clean the table according to SRS FR-4."""
    mapping = match_columns(df)  # raises ETLError when a needed column cannot be found
    df, column_matches = apply_mapping(df, mapping)
    missing = []
    if missing:
        raise ETLError("Missing columns: " + ", ".join(missing))

    df = df[REQUIRED_COLUMNS].copy()
    rows_read = len(df)

    # 1. Drop rows with more than 50% missing values
    keep = df.notna().sum(axis=1) >= len(REQUIRED_COLUMNS) / 2
    rows_dropped = int((~keep).sum())
    df = df[keep]

    # 2. Remove exact duplicate rows
    before = len(df)
    df = df.drop_duplicates()
    duplicates_removed = before - len(df)

    # 3. Convert types, reject rows that cannot be converted or are negative
    before = len(df)
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce", dayfirst=dayfirst)
    for col in ["Quantity Sold", "Unit Price", "Total Revenue"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=REQUIRED_COLUMNS + [])
    df = df[(df["Quantity Sold"] >= 0) & (df["Unit Price"] >= 0)]
    df["Product Name"] = df["Product Name"].astype(str).str.strip()
    df = df[df["Product Name"] != ""]
    rows_rejected = before - len(df)

    # 4. Count (but keep) rows whose total does not match quantity x price
    expected = df["Quantity Sold"] * df["Unit Price"]
    tolerance = (expected.abs() * 0.01).clip(lower=0.01)
    revenue_mismatches = int(((df["Total Revenue"] - expected).abs() > tolerance).sum())

    df["Date"] = df["Date"].dt.date
    df["Quantity Sold"] = df["Quantity Sold"].astype(int)
    return ETLResult(
        data=df.reset_index(drop=True),
        rows_read=rows_read,
        rows_dropped=rows_dropped,
        duplicates_removed=duplicates_removed,
        rows_rejected=rows_rejected,
        revenue_mismatches=revenue_mismatches,
        column_matches=column_matches,
    )


def run_file(file_path: Path, dayfirst: bool = False) -> ETLResult:
    """Extract + transform one file."""
    return transform(extract(file_path), dayfirst=dayfirst)
