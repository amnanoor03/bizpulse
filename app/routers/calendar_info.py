from fastapi import APIRouter

from app.services.pk_calendar import upcoming_event

router = APIRouter(prefix="/calendar", tags=["calendar"])


@router.get("/next")
def next_event():
    """The next Pakistani event, for the home page badge. Public, no personal data."""
    return upcoming_event()
