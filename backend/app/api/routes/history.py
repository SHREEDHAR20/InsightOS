"""Analysis history route (aggregated activity across datasets)."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models import CleaningOperation, Conversation, Dataset, DatasetActivity, Report, User

router = APIRouter(prefix="/history", tags=["history"])


@router.get("")
def history(
    limit: int = 50,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    datasets = db.scalars(
        select(Dataset).where(Dataset.user_id == user.id).order_by(Dataset.created_at.desc())
    )
    activities = db.scalars(
        select(DatasetActivity)
        .where(DatasetActivity.user_id == user.id)
        .order_by(DatasetActivity.created_at.desc())
        .limit(limit)
    )
    cleanings = db.scalars(
        select(CleaningOperation)
        .where(CleaningOperation.user_id == user.id)
        .order_by(CleaningOperation.created_at.desc())
        .limit(limit)
    )
    conversations = db.scalars(
        select(Conversation)
        .where(Conversation.user_id == user.id)
        .order_by(Conversation.created_at.desc())
        .limit(limit)
    )
    reports = db.scalars(
        select(Report)
        .where(Report.user_id == user.id)
        .order_by(Report.created_at.desc())
        .limit(limit)
    )
    return {
        "datasets": [
            {"id": d.id, "name": d.name, "status": d.status, "row_count": d.row_count,
             "created_at": d.created_at}
            for d in datasets
        ],
        "activity": [
            {"dataset_id": a.dataset_id, "activity_type": a.activity_type,
             "detail": a.detail, "created_at": a.created_at}
            for a in activities
        ],
        "cleaning": [
            {"dataset_id": c.dataset_id, "operation_type": c.operation_type,
             "description": c.description, "created_at": c.created_at}
            for c in cleanings
        ],
        "conversations": [
            {"id": c.id, "dataset_id": c.dataset_id, "title": c.title,
             "created_at": c.created_at}
            for c in conversations
        ],
        "reports": [
            {"id": r.id, "dataset_id": r.dataset_id, "title": r.title,
             "report_type": r.report_type, "created_at": r.created_at}
            for r in reports
        ],
    }
