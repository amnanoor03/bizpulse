import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

# 2026-01-10 is a Saturday, 2026-02-10 and 2026-03-10 are Tuesdays
KNOWN_CSV = (
    "Date,Product Name,Quantity Sold,Unit Price,Total Revenue\n"
    "2026-01-10,A,10,100,1000\n"
    "2026-02-10,A,15,100,1500\n"
    "2026-03-10,B,5,100,500\n"
).encode()


def login_new_user() -> None:
    client.cookies.clear()
    email = f"chart_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/auth/register",
        json={"business_name": "Chart Store", "email": email, "password": "Test1234"},
    )
    client.post("/auth/login", json={"email": email, "password": "Test1234"})


def upload_known_data() -> None:
    r = client.post("/uploads", files={"file": ("known.csv", KNOWN_CSV, "text/csv")})
    assert r.status_code == 202


def test_charts_require_login():
    client.cookies.clear()
    assert client.get("/dashboard/charts").status_code == 401


def test_new_user_has_no_chart_data():
    login_new_user()
    assert client.get("/dashboard/charts").json() == {"has_data": False}


def test_monthly_revenue_trend():
    login_new_user()
    upload_known_data()
    charts = client.get("/dashboard/charts").json()
    assert charts["monthly_revenue"] == [
        {"month": "2026-01", "revenue": 1000.0},
        {"month": "2026-02", "revenue": 1500.0},
        {"month": "2026-03", "revenue": 500.0},
    ]


def test_product_performance_is_sorted_best_first():
    login_new_user()
    upload_known_data()
    products = client.get("/dashboard/charts").json()["product_performance"]
    assert products == [
        {"product": "A", "revenue": 2500.0, "units": 25},
        {"product": "B", "revenue": 500.0, "units": 5},
    ]


def test_heatmap_puts_sales_on_the_right_weekday_and_month():
    login_new_user()
    upload_known_data()
    heat = client.get("/dashboard/charts").json()["heatmap"]
    assert heat["months"] == ["2026-01", "2026-02", "2026-03"]
    assert heat["weekdays"] == ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    values = heat["values"]  # values[weekday][month]
    assert values[5][0] == 1000.0  # Saturday, January
    assert values[1][1] == 1500.0  # Tuesday, February
    assert values[1][2] == 500.0  # Tuesday, March
    assert sum(sum(row) for row in values) == 3000.0  # nothing lost, nothing invented


def test_date_filter_applies_to_charts():
    login_new_user()
    upload_known_data()
    charts = client.get("/dashboard/charts", params={"start": "2026-02-01"}).json()
    assert [m["month"] for m in charts["monthly_revenue"]] == ["2026-02", "2026-03"]