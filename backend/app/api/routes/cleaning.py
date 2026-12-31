"""Data cleaning routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_dataset
from app.database.session import get_db
from app.models import CleaningOperation, Dataset, User
from app.schemas import CleaningRequest
from app.services import cleaning
from app.services import datasets as dataset_service
from app.utils.dataframe import write_parquet
from app.services import storage

router = APIRouter(prefix="/datasets", tags=["cleaning"])


@router.get("/cleaning/operations")
def list_operations() -> dict:
    return {"operations": cleaning.SUPPORTED_OPERATIONS}


@router.post("/{dataset_id}/clean")
def clean_dataset(
    payload: CleaningRequest,
    dataset: Dataset = Depends(get_owned_dataset),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    df = dataset_service.load_frame(dataset)
    ops = [o.model_dump() for o in payload.operations]

    if not payload.apply:
        result = cleaning.preview(df, ops)
        result["applied"] = False
        return result

    transformed, log = cleaning.apply_operations(df, ops)
    write_parquet(transformed, storage.current_parquet_path(dataset.id))
    dataset.current_path = storage.relative_to_storage(storage.current_parquet_path(dataset.id))
    dataset.row_count = int(len(transformed))
    dataset.column_count = int(transformed.shape[1])
    # invalidate cached profile (data changed)
    dataset.profile_json = ""
    dataset.status = "cleaned"

    for entry in log:
        db.add(
            CleaningOperation(
                dataset_id=dataset.id,
                user_id=user.id,
                operation_type=entry["type"],
                params_json=__import__("json").dumps(entry["params"]),
                description=entry["description"],
                rows_before=entry["rows_before"],
                rows_after=entry["rows_after"],
                cols_before=entry["cols_before"],
                cols_after=entry["cols_after"],
            )
        )
    db.commit()
    dataset_service.record_activity(
        db, dataset.id, user.id, "clean", f"Applied {len(log)} cleaning operation(s)"
    )

    before = cleaning.summarize(df)
    after = cleaning.summarize(transformed)
    return {
        "applied": True,
        "operations": log,
        "before": before,
        "after": after,
        "diff": {
            "rows_removed": before["row_count"] - after["row_count"],
            "columns_removed": before["column_count"] - after["column_count"],
            "missing_removed": before["missing_values"] - after["missing_values"],
            "duplicates_removed": before["duplicate_rows"] - after["duplicate_rows"],
        },
    }


@router.get("/{dataset_id}/cleaning-history")
def cleaning_history(
    dataset: Dataset = Depends(get_owned_dataset),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.scalars(
        select(CleaningOperation)
        .where(CleaningOperation.dataset_id == dataset.id)
        .order_by(CleaningOperation.created_at.desc())
    )
    return [
        {
            "id": r.id,
            "operation_type": r.operation_type,
            "description": r.description,
            "rows_before": r.rows_before,
            "rows_after": r.rows_after,
            "cols_before": r.cols_before,
            "cols_after": r.cols_after,
            "created_at": r.created_at,
        }
        for r in rows
    ]
