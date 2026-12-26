
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

# The pages are not part of the API reference, so they are hidden from /docs
router = APIRouter(include_in_schema=False)

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"


@router.get("/")
def login_page():
    """Screens 1 and 2 of the SDD: login and registration."""
    return FileResponse(TEMPLATES / "login.html")


@router.get("/dashboard")
def dashboard_page():
    """Screen 3 of the SDD: the dashboard (its data comes from the protected API)."""
    return FileResponse(TEMPLATES / "dashboard.html")


@router.get("/upload")
def upload_page():
    """Screen 4 of the SDD: upload sales data."""
    return FileResponse(TEMPLATES / "upload.html")


@router.get("/forecast-page")
def forecast_page():
    """Screen 6 of the SDD: the sales forecast."""
    return FileResponse(TEMPLATES / "forecast.html")


@router.get("/reports-page")
def reports_page():
    """Screen 7 of the SDD: reports."""
    return FileResponse(TEMPLATES / "reports.html")


@router.get("/activity-page")
def activity_page():
    """FR-11: the Data Activity Log."""
    return FileResponse(TEMPLATES / "activity.html")

@router.get("/home")
def home_page():
    """The landing (welcome) page for visitors who are not logged in."""
    return FileResponse(TEMPLATES / "home.html")


@router.get("/privacy")
def privacy_page():
    """The Privacy Policy page (SRS PRV-5)."""
    return FileResponse(TEMPLATES / "privacy.html")


@router.get("/admin-page")
def admin_page():
    """FR-12: the admin panel page (the data behind it is protected by role)."""
    return FileResponse(TEMPLATES / "admin.html")


@router.get("/forgot-password")
def forgot_page():
    """FR-9: ask for a password reset link."""
    return FileResponse(TEMPLATES / "forgot.html")


@router.get("/reset-password")
def reset_page():
    """FR-9: choose a new password (the token comes in the link)."""
    return FileResponse(TEMPLATES / "reset.html")
