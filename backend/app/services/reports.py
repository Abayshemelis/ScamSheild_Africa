"""In-memory community scam report store for Hackathon MVP."""

from datetime import datetime, timezone
import uuid

from app.schemas import ReportStatus, ScamReportCreate, ScamReportOut


class ReportStore:
    def __init__(self) -> None:
        self._reports: dict[str, ScamReportOut] = {}

    def create(self, payload: ScamReportCreate) -> ScamReportOut:
        report_id = str(uuid.uuid4())[:8]
        record = ScamReportOut(
            id=report_id,
            report_type=payload.report_type,
            content_reference=payload.content_reference,
            description=payload.description,
            source_platform=payload.source_platform,
            language=payload.language,
            status="pending",
            created_at=datetime.now(timezone.utc),
        )
        self._reports[report_id] = record
        return record

    def list_all(self) -> list[ScamReportOut]:
        return sorted(self._reports.values(), key=lambda r: r.created_at, reverse=True)

    def update_status(self, report_id: str, status: ReportStatus) -> ScamReportOut | None:
        if report_id not in self._reports:
            return None
        updated = self._reports[report_id].model_copy(update={"status": status})
        self._reports[report_id] = updated
        return updated


report_store = ReportStore()

