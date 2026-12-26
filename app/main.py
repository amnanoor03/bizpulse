from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.routers import activity, auth, dashboard, forecast, insights, pages, reports, uploads

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="BizPulse", version="1.1")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
app.include_router(pages.router)
app.include_router(auth.router)
app.include_router(uploads.router)
app.include_router(dashboard.router)
app.include_router(forecast.router)
app.include_router(insights.router)
app.include_router(reports.router)
app.include_router(activity.router)


@app.get("/health")
def health():
    """Simple check that the app is running."""
    return {"status": "ok"}
from app.routers import profile as profile_router
app.include_router(profile_router.router)


from app.routers import demo as demo_router
app.include_router(demo_router.router)


from app.routers import calendar_info as calendar_router
app.include_router(calendar_router.router)


from app.routers import admin as admin_router
app.include_router(admin_router.router)


from app.routers import password_reset as reset_router
app.include_router(reset_router.router)

