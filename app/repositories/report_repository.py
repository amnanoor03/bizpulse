import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.report import Report


class ReportRepository:
    """All queries on reports. Every query is filtered by user_id (SRS PRV-3)."""

    def __init__(self, db: Session):
        self.db = db

    def create(self, user_id: uuid.UUID, report_type: str, file_path: str) -> Report:
        report = Report(user_id=user_id, report_type=report_type, file_path=file_path)
        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)
        return report

    def get_for_user(self, report_id: uuid.UUID, user_id: uuid.UUID) -> Report | None:
        """Find a report, but only if it belongs to this user."""
        return self.db.scalar(
            select(Report).where(Report.report_id == report_id, Report.user_id == user_id)
        )

    def list_for_user(self, user_id: uuid.UUID) -> list[Report]:
        return list(
            self.db.scalars(
                select(Report)
                .where(Report.user_id == user_id)
                .order_by(Report.generated_at.desc())
            )
        )

    def add_download(self, report: Report) -> None:
        report.download_count = (report.download_count or 0) + 1
        self.db.commit()