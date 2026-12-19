import time
import uuid
from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.main import app
from app.services.report_pdf import ReportData, build_pdf

client = TestClient(app)
WEEK = [10, 20, 30, 40, 50, 60, 70]


def csv_for(days: int, start: date) -> bytes:
    lines = ["Date,Product Name,Quantity Sold,Unit Price,Total Revenue"]
    for i in range(days):
        value = WEEK[(start + timedelta(days=i)).weekday()]
        lines.append(f"{start + timedelta(days=i)},A,1,{value},{value}")
    return ("\n".join(lines) + "\n").encode()


def login_new_user() -> None:
    client.cookies.clear()
    email = f"rep_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/auth/register",
        json={"business_name": "Report Store", "email": email, "password": "Test1234"},
    )
    client.post("/auth/login", json={"email": email, "password": "Test1234"})


def sample_forecast() -> dict:
    start = date(2026, 12, 1)
    first = start + timedelta(days=10)
    return {
        "model": "Gradient Boosting",
        "accuracy": 82.3,
        "baseline_accuracy": 76.6,
        "forecast_total": 225000.0,
        "peak_day": {"date": first.isoformat(), "revenue": 45000.0},
        "history": [{"date": (start + timedelta(days=i)).isoformat(), "revenue": 40000.0 + 1000 * i}
                    for i in range(10)],
        "forecast": [{"date": (first + timedelta(days=i)).isoformat(), "predicted": 45000.0,
                      "lower": 35000.0, "upper": 55000.0} for i in range(5)],
    }


def sample_data(name: str = "Ahmed Store", forecast=None) -> ReportData:
    return ReportData(
        business_name=name,
        generated_on=date(2026, 12, 19),
        kpis={"has_data": True, "total_revenue": 3000.0, "top_product": {"name": "A", "units_sold": 25},
              "growth_rate": 50.0, "avg_order_value": 1000.0},
        charts={
            "monthly_revenue": [{"month": "2026-01", "revenue": 1000.0},
                                {"month": "2026-02", "revenue": 1500.0},
                                {"month": "2026-03", "revenue": 500.0}],
            "product_performance": [{"product": "A", "revenue": 2500.0, "units": 25},
                                    {"product": "B", "revenue": 500.0, "units": 5}],
        },
        insight="Your sales total PKR 3,000 over 60 days.",
        forecast=forecast,
    )


def test_reports_require_login():
    client.cookies.clear()
    assert client.post("/reports").status_code == 401
    assert client.get("/reports").status_code == 401
    assert client.get(f"/reports/{uuid.uuid4()}/download").status_code == 401


def test_no_data_gives_a_clear_409():
    login_new_user()
    r = client.post("/reports")
    assert r.status_code == 409 and "Upload your sales data" in r.json()["detail"]


def test_pdf_without_forecast_has_name_and_sections(tmp_path):
    path = tmp_path / "plain.pdf"
    build_pdf(path, sample_data(), compress=False)
    raw = path.read_bytes()
    assert raw.startswith(b"%PDF")
    assert b"Ahmed Store" in raw and b"Key figures" in raw
    assert b"No forecast yet" in raw and b"BizPulse" in raw


def test_pdf_with_forecast_shows_model_and_accuracy(tmp_path):
    path = tmp_path / "forecast.pdf"
    build_pdf(path, sample_data(forecast=sample_forecast()), compress=False)
    raw = path.read_bytes()
    assert b"Gradient Boosting" in raw and b"82.3%" in raw


def test_names_with_markup_characters_do_not_break_the_pdf(tmp_path):
    path = tmp_path / "odd.pdf"
    build_pdf(path, sample_data(name="A & B <Store>"), compress=False)
    assert b"A & B" in path.read_bytes()


def test_report_is_generated_listed_and_downloadable():
    login_new_user()
    client.post("/uploads", files={"file": ("s.csv", csv_for(60, date(2026, 1, 1)), "text/csv")})

    started = time.perf_counter()
    r = client.post("/reports")
    elapsed = time.perf_counter() - started
    assert r.status_code == 201
    assert elapsed < 10  # SRS PER-4: ready within 10 seconds

    listed = client.get("/reports").json()
    assert len(listed) == 1 and listed[0]["download_count"] == 0

    d = client.get(r.json()["download_url"])
    assert d.status_code == 200 and d.headers["content-type"] == "application/pdf"
    assert d.content.startswith(b"%PDF") and len(d.content) > 20_000  # charts are inside
    assert client.get("/reports").json()[0]["download_count"] == 1


def test_user_cannot_download_another_users_report():
    login_new_user()
    client.post("/uploads", files={"file": ("s.csv", csv_for(60, date(2026, 1, 1)), "text/csv")})
    url = client.post("/reports").json()["download_url"]
    login_new_user()  # a different user now
    assert client.get(url).status_code == 404


def test_reports_page_and_script_are_served():
    r = client.get("/reports-page")
    assert r.status_code == 200 and "Generate report" in r.text
    assert client.get("/static/js/reports.js").status_code == 200