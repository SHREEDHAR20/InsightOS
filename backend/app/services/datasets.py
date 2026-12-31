"""Dataset orchestration service (creation, ownership-safe access, activity log)."""
from __future__ import annotations

import uuid

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging_conf import get_logger
from app.models import Dataset, DatasetActivity, User
from app.services import ingestion, storage

logger = get_logger(__name__)


def record_activity(db: Session, dataset_id: str, user_id: int, activity_type: str,
                    detail: str = "") -> None:
    db.add(DatasetActivity(dataset_id=dataset_id, user_id=user_id,
                           activity_type=activity_type, detail=detail))
    db.commit()


def create_from_upload(db: Session, user: User, name: str, filename: str,
                       content: bytes) -> Dataset:
    dataset_id = str(uuid.uuid4())
    try:
        meta = ingestion.ingest(user.id, dataset_id, filename, content)
    except Exception:
        # clean up any partial files
        import shutil

        shutil.rmtree(storage.dataset_dir(dataset_id), ignore_errors=True)
        raise

    dataset = Dataset(
        id=dataset_id,
        user_id=user.id,
        name=name or filename,
        original_filename=filename,
        file_type=meta["file_type"],
        size_bytes=meta["size_bytes"],
        row_count=meta["row_count"],
        column_count=meta["column_count"],
        status="uploaded",
        raw_path=meta["raw_path"],
        current_path=meta["current_path"],
    )
    db.add(dataset)
    db.commit()
    db.refresh(dataset)
    record_activity(db, dataset.id, user.id, "upload",
                    f"Uploaded {filename} ({meta['row_count']} rows)")
    return dataset


def list_for_user(db: Session, user: User) -> list[Dataset]:
    return list(
        db.scalars(
            select(Dataset).where(Dataset.user_id == user.id).order_by(Dataset.created_at.desc())
        )
    )


def load_frame(dataset: Dataset) -> pd.DataFrame:
    return ingestion.load_current(dataset.id)
