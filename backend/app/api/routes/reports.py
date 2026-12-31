"""Report generation and download routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.errors import NotFoundError, PermissionDeniedError, ValidationError
from app.database.session import get_db
from app.models import Dataset, Report, User
from app.schemas import ReportOut, ReportRequest
from app.services import datasets as dataset_service
from app.services import reporting, storage

router = APIRouter(prefix="/reports", tags=["reports"])

_CONTENT_TYPES = {
    "pdf": "application/pdf",
    "excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "csv": "text/csv",
}
_EXTENSIONS = {"pdf": "pdf", "excel": "xlsx", "csv": "csv"}


@router.post("/generate", response_model=ReportOut)
def generate(
    payload: ReportRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Report:
    if payload.report_type not in _CONTENT_TYPES:
        raise ValidationError("report_type must be one of pdf, excel, csv.")
    dataset = db.get(Dataset, payload.dataset_id)
    if dataset is None:
        raise NotFoundError("Dataset not found.")
    if dataset.user_id != user.id:
        raise PermissionDeniedError("You do not have access to this dataset.")

    df = dataset_service.load_frame(dataset)
    title = payload.title or f"{dataset.name} – Analytics Report"
    report_data = reporting.build_report_data(df, title)

    if payload.report_type == "pdf":
        content = reporting.to_pdf(report_data)
    elif payload.report_type == "excel":
        content = reporting.to_excel(df, report_data)
    else:
        content = reporting.to_csv(df)

    report_id_dir = storage.settings.reports_path / dataset.id
    report_id_dir.mkdir(parents=True, exist_ok=True)
    import uuid

    filename = f"{uuid.uuid4().hex}.{_EXTENSIONS[payload.report_type]}"
    file_path = report_id_dir / filename
    file_path.write_bytes(content)

    report = Report(
        dataset_id=dataset.id,
        user_id=user.id,
        title=title,
        report_type=payload.report_type,
        path=storage.relative_to_storage(file_path),
        size_bytes=len(content),
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    dataset_service.record_activity(db, dataset.id, user.id, "report",
                                    f"Generated {payload.report_type} report")
    return report


@router.get("", response_model=list[ReportOut])
def list_reports(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> list[Report]:
    return list(
        db.scalars(
            select(Report).where(Report.user_id == user.id).order_by(Report.created_at.desc())
        )
    )


@router.get("/{report_id}/download")
def download(
    report_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    report = db.get(Report, report_id)
    if report is None or report.user_id != user.id:
        raise NotFoundError("Report not found.")
    path = storage.resolve_relative(report.path)
    if not path.exists():
        raise NotFoundError("Report file is missing on disk.")
    return Response(
        content=path.read_bytes(),
        media_type=_CONTENT_TYPES.get(report.report_type, "application/octet-stream"),
        headers={"Content-Disposition": f'attachment; filename="insightos_report.{_EXTENSIONS.get(report.report_type, "bin")}"'},
    )
