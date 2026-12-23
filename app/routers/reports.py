import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.repositories.report_repository import ReportRepository
from app.services.activity_log_service import record_event
from app.services.report_service import NoDataError, ReportService

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_report(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-8: build a PDF report from the owner's current data."""
    try:
        report = ReportService(db).generate(current_user)
    except NoDataError:
        raise HTTPException(status_code=409, detail="Upload your sales data first.")
    record_event(db, current_user.user_id, "report_generated", "PDF business report generated")
    return {
        "report_id": str(report.report_id),
        "generated_at": report.generated_at.isoformat(),
        "download_url": f"/reports/{report.report_id}/download",
    }


@router.get("")
def list_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Report history of the logged-in user, newest first."""
    reports = ReportRepository(db).list_for_user(current_user.user_id)
    return [
        {
            "report_id": str(r.report_id),
            "report_type": r.report_type,
            "generated_at": r.generated_at.isoformat(),
            "download_count": r.download_count,
        }
        for r in reports
    ]


@router.get("/{report_id}/download")
def download_report(
    report_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Download one report (only its owner can)."""
    repo = ReportRepository(db)
    report = repo.get_for_user(report_id, current_user.user_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    path = Path(report.file_path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="The report file is missing")
    repo.add_download(report)
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=f"BizPulse_Report_{report.generated_at:%Y-%m-%d}.pdf",
    )