"""Match the columns of an uploaded file to the five fields BizPulse needs (SRS FR-13)."""
import itertools
import re
import warnings

import pandas as pd

FIELDS = ["Date", "Product Name", "Quantity Sold", "Unit Price", "Total Revenue"]
NUMBER_FIELDS = ("Quantity Sold", "Unit Price", "Total Revenue")

ALIASES = {
    "Date": ["date", "sale date", "sales date", "order date", "invoice date", "bill date",
             "transaction date", "dated", "day", "tarikh", "tareekh"],
    "Product Name": ["product name", "product", "item", "item name", "items", "description",
                     "particulars", "product title", "article", "sku", "name", "maal", "saman"],
    "Quantity Sold": ["quantity sold", "quantity", "qty", "qty sold", "units sold", "units",
                      "pieces", "pcs", "count", "no of items", "tadad", "miqdar"],
    "Unit Price": ["unit price", "price", "rate", "unit rate", "selling price", "sale price",
                   "price per unit", "mrp", "qeemat", "keemat"],
    "Total Revenue": ["total revenue", "revenue", "total", "amount", "total amount",
                      "sales amount", "sales", "line total", "net amount", "total price",
                      "value", "bill amount", "raqam"],
}


def _norm(name) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(name).lower()).strip()


def _by_name(df) -> dict:
    """Step 1: match by the column name (capitals, spaces and symbols are ignored)."""
    found: dict = {}
    names = {col: _norm(col) for col in df.columns}
    for field in FIELDS:
        for alias in ALIASES[field]:
            hit = [c for c, n in names.items() if n == alias and c not in found.values()]
            if hit:
                found[field] = hit[0]
                break
    return found


def _is_date(series) -> bool:
    if series.empty or pd.api.types.is_numeric_dtype(series):
        return False
    if pd.api.types.is_datetime64_any_dtype(series):
        return True
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        parsed = pd.to_datetime(series.astype(str), errors="coerce")
    return bool(parsed.notna().mean() >= 0.8)


def _numeric_columns(df, skip) -> dict:
    out = {}
    for col in df.columns:
        if col in skip:
            continue
        values = pd.to_numeric(df[col], errors="coerce")
        if values.notna().mean() >= 0.8:
            out[col] = values
    return out


def _multiplies(q, p, r) -> bool:
    """True when quantity x price equals the total on at least 90% of the rows."""
    both = q.notna() & p.notna() & r.notna()
    if both.sum() < 3:
        return False
    close = (q * p - r).abs() <= (r.abs() * 0.01).clip(lower=0.01)
    return bool(close[both].mean() >= 0.9)


def _find_numbers(nums, known) -> dict:
    """Step 3: find quantity, price and total by testing quantity x price = total."""
    missing = [f for f in NUMBER_FIELDS if f not in known]
    pool = [c for c in nums if c not in known.values()]
    if not missing or len(pool) > 8:
        return known
    for combo in itertools.permutations(pool, len(missing)):
        trial = dict(known)
        trial.update(zip(missing, combo))
        cols = [trial.get(f) for f in NUMBER_FIELDS]
        if None in cols or any(c not in nums for c in cols):
            continue
        q, p, r = (nums[c] for c in cols)
        if _multiplies(q, p, r):
            if "Quantity Sold" in missing and "Unit Price" in missing and q.median() > p.median():
                trial["Quantity Sold"], trial["Unit Price"] = trial["Unit Price"], trial["Quantity Sold"]
            return trial
    # No total column in the file: the smaller numbers are the quantity, the larger the price
    lacking = [f for f in NUMBER_FIELDS[:2] if f not in known]
    if "Total Revenue" not in known and lacking and len(pool) == len(lacking):
        trial = dict(known)
        trial.update(zip(lacking, sorted(pool, key=lambda c: nums[c].median())))
        return trial
    return known


def match_columns(df) -> dict:
    """Return {field: source column, or None for a total that will be calculated}.

    Raises ETLError when the date, product, quantity or price cannot be found.
    """
    found = _by_name(df)
    claimed = set(found.values())
    if "Date" not in found:
        for col in df.columns:
            if col not in claimed and _is_date(df[col].dropna().head(300)):
                found["Date"] = col
                claimed.add(col)
                break
    if "Product Name" not in found:
        for col in df.columns:
            if col in claimed:
                continue
            sample = df[col].dropna().head(300)
            if sample.empty or pd.api.types.is_numeric_dtype(sample) or _is_date(sample):
                continue
            if sample.nunique() / len(sample) < 0.6:  # product names repeat
                found["Product Name"] = col
                claimed.add(col)
                break
    if any(f not in found for f in NUMBER_FIELDS):
        text_like = {found.get("Date"), found.get("Product Name")}
        text_like |= {c for c in df.columns if c not in claimed and _is_date(df[c].dropna().head(300))}
        found = _find_numbers(_numeric_columns(df.head(2000), text_like), found)
    needed = [f for f in FIELDS if f != "Total Revenue" and f not in found]
    if needed:
        from app.services.etl_pipeline import ETLError

        raise ETLError(
            "Missing columns: " + ", ".join(needed)
            + ". Columns found in your file: " + ", ".join(str(c) for c in df.columns)
        )
    return {f: found.get(f) for f in FIELDS}


def apply_mapping(df, mapping):
    """Build the five-column table, and report which uploaded column was used for each field."""
    data = pd.DataFrame({f: df[src] for f, src in mapping.items() if src is not None})
    matches = {f: str(src) for f, src in mapping.items() if src is not None and str(src) != f}
    if mapping["Total Revenue"] is None:
        data["Total Revenue"] = (
            pd.to_numeric(data["Quantity Sold"], errors="coerce")
            * pd.to_numeric(data["Unit Price"], errors="coerce")
        )
        matches["Total Revenue"] = "calculated (quantity x price)"
    return data[FIELDS], matches
