import uuid

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.column_matcher import apply_mapping, match_columns
from app.services.etl_pipeline import REQUIRED_COLUMNS, ETLError, transform

client = TestClient(app)


def login_new_user():
    client.cookies.clear()
    email = f"col_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/auth/register", json={"business_name": "Col Shop", "email": email, "password": "Test1234"})
    client.post("/auth/login", json={"email": email, "password": "Test1234"})


def shop_frame(names):
    rows = []
    for i in range(30):
        qty = (i % 5) + 1
        price = [100, 250, 400][i % 3]
        rows.append([f"2026-01-{(i % 28) + 1:02d}", ["Ring", "Chain", "Bangle"][i % 3], qty, price, qty * price])
    return pd.DataFrame(rows, columns=names)


def test_common_names_are_matched():
    m = match_columns(shop_frame(["Sale Date", "Item", "Qty", "Rate", "Amount"]))
    assert m == {"Date": "Sale Date", "Product Name": "Item", "Quantity Sold": "Qty",
                 "Unit Price": "Rate", "Total Revenue": "Amount"}


def test_extra_columns_are_ignored():
    df = shop_frame(["Sale Date", "Item", "Qty", "Rate", "Amount"])
    df["Branch"] = "Main"
    assert "Branch" not in match_columns(df).values()


def test_unnamed_columns_are_found_by_their_values():
    df = shop_frame(["a", "b", "c", "d", "e"])[["a", "b", "d", "c", "e"]]  # price before quantity
    m = match_columns(df)
    assert m == {"Date": "a", "Product Name": "b", "Quantity Sold": "c",
                 "Unit Price": "d", "Total Revenue": "e"}


def test_missing_total_is_calculated():
    df = shop_frame(["Tarikh", "Item Name", "Qty", "Rate", "Amount"]).drop(columns=["Amount"])
    m = match_columns(df)
    assert m["Total Revenue"] is None
    data, matches = apply_mapping(df, m)
    assert list(data.columns) == REQUIRED_COLUMNS
    assert matches["Total Revenue"].startswith("calculated")
    assert (data["Total Revenue"] == data["Quantity Sold"] * data["Unit Price"]).all()


def test_hopeless_file_still_fails_clearly():
    with pytest.raises(ETLError) as err:
        match_columns(pd.DataFrame({"Foo": [1, 2, 3], "Bar": [4, 5, 6]}))
    assert str(err.value).startswith("Missing columns")


def test_transform_reports_what_it_matched():
    result = transform(shop_frame(["Sale Date", "Item", "Qty", "Rate", "Amount"]))
    assert list(result.data.columns) == REQUIRED_COLUMNS
    assert result.column_matches["Product Name"] == "Item"


def test_upload_with_other_column_names_works():
    login_new_user()
    body = shop_frame(["Sale Date", "Item", "Qty", "Rate", "Amount"]).to_csv(index=False).encode()
    r = client.post("/uploads", files={"file": ("shop.csv", body, "text/csv")})
    status = client.get(f"/uploads/{r.json()['upload_id']}/status").json()
    assert status["status"] == "completed"
    assert status["column_mapping"]["Product Name"] == "Item"


def test_upload_without_a_total_column_calculates_it():
    login_new_user()
    body = b"Tarikh,Item,Qty,Rate\n2026-01-01,Ring,2,100\n2026-01-02,Ring,3,100\n2026-01-03,Chain,1,250\n"
    client.post("/uploads", files={"file": ("nototal.csv", body, "text/csv")})
    text = client.get("/account/export").text
    assert "200.00" in text and "300.00" in text and "250.00" in text


def test_exact_column_names_need_no_mapping():
    login_new_user()
    body = shop_frame(REQUIRED_COLUMNS).to_csv(index=False).encode()
    r = client.post("/uploads", files={"file": ("exact.csv", body, "text/csv")})
    status = client.get(f"/uploads/{r.json()['upload_id']}/status").json()
    assert status["status"] == "completed" and status["column_mapping"] is None


def test_upload_page_mentions_automatic_matching():
    assert "matched automatically" in client.get("/upload").text
