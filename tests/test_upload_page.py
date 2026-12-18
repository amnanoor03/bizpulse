import io
import uuid

import pandas as pd
from fastapi.testclient import TestClient

from app.main import app
from app.services.etl_pipeline import REQUIRED_COLUMNS, transform

client = TestClient(app)

# 03/04/2026 is 3 April if day-first, 4 March if month-first
AMBIGUOUS_CSV = (
    "Date,Product Name,Quantity Sold,Unit Price,Total Revenue\n"
    "03/04/2026,A,1,100,100\n"
).encode()


def login_new_user() -> None:
    client.cookies.clear()
    email = f"page_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/auth/register",
        json={"business_name": "Page Store", "email": email, "password": "Test1234"},
    )
    client.post("/auth/login", json={"email": email, "password": "Test1234"})


def first_sale_month(dayfirst: bool) -> str:
    login_new_user()
    r = client.post(
        "/uploads",
        files={"file": ("dates.csv", AMBIGUOUS_CSV, "text/csv")},
        data={"dayfirst": "true" if dayfirst else "false"},
    )
    assert r.status_code == 202
    return client.get("/dashboard/charts").json()["monthly_revenue"][0]["month"]


def test_upload_page_and_script_are_served():
    r = client.get("/upload")
    assert r.status_code == 200
    assert "Upload sales data" in r.text
    assert client.get("/static/js/upload.js").status_code == 200


def test_template_requires_login():
    client.cookies.clear()
    assert client.get("/uploads/template").status_code == 401


def test_template_has_required_columns_and_is_itself_valid():
    login_new_user()
    r = client.get("/uploads/template")
    assert r.status_code == 200
    df = pd.read_csv(io.BytesIO(r.content))
    assert list(df.columns) == REQUIRED_COLUMNS
    assert len(transform(df).data) == 1  # the example row passes the cleaning rules


def test_day_first_choice_is_respected():
    assert first_sale_month(dayfirst=True) == "2026-04"  # 3 April
    assert first_sale_month(dayfirst=False) == "2026-03"  # 4 March