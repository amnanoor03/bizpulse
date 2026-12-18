import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

# Jan 1000 + Feb 1500 + Mar 500 = 3000 revenue in 3 rows
KNOWN_CSV = (
    "Date,Product Name,Quantity Sold,Unit Price,Total Revenue\n"
    "2026-01-10,A,10,100,1000\n"
    "2026-02-10,A,15,100,1500\n"
    "2026-03-10,B,5,100,500\n"
).encode()


def login_new_user() -> None:
    client.cookies.clear()
    email = f"dash_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/auth/register",
        json={"business_name": "Dash Store", "email": email, "password": "Test1234"},
    )
    client.post("/auth/login", json={"email": email, "password": "Test1234"})


def upload_known_data() -> None:
    r = client.post("/uploads", files={"file": ("known.csv", KNOWN_CSV, "text/csv")})
    assert r.status_code == 202
    status = client.get(f"/uploads/{r.json()['upload_id']}/status").json()["status"]
    assert status == "completed"


def test_kpis_require_login():
    client.cookies.clear()
    assert client.get("/dashboard/kpis").status_code == 401


def test_new_user_has_no_data():
    login_new_user()
    assert client.get("/dashboard/kpis").json() == {"has_data": False}


def test_kpis_match_hand_calculation():
    login_new_user()
    upload_known_data()
    k = client.get("/dashboard/kpis").json()
    assert k["has_data"] is True
    assert k["total_revenue"] == 3000.0
    assert k["avg_order_value"] == 1000.0  # 3000 / 3 rows
    assert k["top_product"] == {"name": "A", "units_sold": 25}  # 2500 of 3000 revenue
    assert k["growth_rate"] == 50.0  # Feb 1500 vs Jan 1000


def test_date_filter_limits_the_numbers():
    login_new_user()
    upload_known_data()
    k = client.get("/dashboard/kpis", params={"start": "2026-02-01"}).json()
    assert k["total_revenue"] == 2000.0  # Feb + Mar only
    assert k["top_product"] == {"name": "A", "units_sold": 15}
    assert k["growth_rate"] is None  # only two months left, not enough


def test_user_cannot_see_another_users_data():
    login_new_user()
    upload_known_data()
    login_new_user()  # a different user now
    assert client.get("/dashboard/kpis").json() == {"has_data": False}