"""Creates sample sales CSV files for testing BizPulse (not part of the app)."""
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(42)  # fixed seed: the same data every run

# product name: (unit price in PKR, average units sold per day)
PRODUCTS = {
    "Type-C Charger": (450, 9),
    "Phone Case": (350, 7),
    "Earphones": (900, 5),
    "Screen Guard": (250, 6),
    "Power Bank": (2200, 3),
    "USB Cable": (300, 6),
    "Bluetooth Speaker": (3500, 1.5),
    "Smart Watch": (4500, 1),
}
COLUMNS = ["Date", "Product Name", "Quantity Sold", "Unit Price", "Total Revenue"]

END = pd.Timestamp("2026-12-13")
days = pd.date_range(END - pd.Timedelta(days=364), END, freq="D")
WEEKDAY = {0: 0.9, 1: 0.85, 2: 0.9, 3: 1.0, 4: 1.3, 5: 1.4, 6: 1.1}  # Mon..Sun
EIDS = [pd.Timestamp("2026-03-20"), pd.Timestamp("2026-05-27")]  # approximate
RAMADAN = (pd.Timestamp("2026-02-18"), pd.Timestamp("2026-03-19"))  # approximate

rows = []
for i, day in enumerate(days):
    factor = WEEKDAY[day.weekday()] * (1 + 0.4 * i / len(days))  # weekly pattern + growth
    if any(0 <= (eid - day).days <= 5 for eid in EIDS):
        factor *= 1.8  # busy days before Eid
    if RAMADAN[0] <= day <= RAMADAN[1]:
        factor *= 1.15
    for name, (price, avg_units) in PRODUCTS.items():
        qty = int(rng.poisson(avg_units * factor))
        if qty == 0:
            continue
        rows.append([day.strftime("%Y-%m-%d"), name, qty, price, qty * price])

clean = pd.DataFrame(rows, columns=COLUMNS)

# A messy copy for testing the ETL cleaning rules
messy = clean.copy()
bad = messy.sample(6, random_state=1).index
messy.loc[bad[:3], "Total Revenue"] += 500   # 3 rows with a wrong total
messy.loc[bad[3:6], "Quantity Sold"] = -2    # 3 rows with a negative quantity
extra = pd.concat([
    messy.sample(10, random_state=2),        # 10 exact duplicate rows
    pd.DataFrame({                           # 5 mostly empty rows
        "Date": ["2026-06-01"] * 5,
        "Product Name": [None] * 5,
        "Quantity Sold": [None] * 5,
        "Unit Price": [None] * 5,
        "Total Revenue": [450] * 5,
    }),
])
messy = pd.concat([messy, extra], ignore_index=True)

out = Path("sample_data")
out.mkdir(exist_ok=True)
clean.to_csv(out / "sales_clean.csv", index=False)
messy.to_csv(out / "sales_messy.csv", index=False)
print(f"clean: {len(clean)} rows, messy: {len(messy)} rows, days: {len(days)}")