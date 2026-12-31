"""Data profiling routes."""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_owned_dataset
from app.database.session import get_db
from app.models import Dataset, User
from app.api.deps import get_current_user
from app.services import datasets as dataset_service
from app.services import profiling

router = APIRouter(prefix="/datasets", tags=["profiling"])


def _get_profile(db: Session, dataset: Dataset, refresh: bool) -> dict:
    if not refresh and dataset.profile_json:
        try:
            return json.loads(dataset.profile_json)
        except json.JSONDecodeError:
            pass
    df = dataset_service.load_frame(dataset)
    profile = profiling.profile_dataframe(df)
    dataset.profile_json = json.dumps(profile)
    if dataset.status == "uploaded":
        dataset.status = "profiled"
    db.commit()
    return profile


@router.get("/{dataset_id}/profile")
def get_profile(
    refresh: bool = Query(default=False),
    dataset: Dataset = Depends(get_owned_dataset),
    db: Session = Depends(get_db),
) -> dict:
    return _get_profile(db, dataset, refresh)


@router.get("/{dataset_id}/quality")
def get_quality(
    dataset: Dataset = Depends(get_owned_dataset),
    db: Session = Depends(get_db),
) -> dict:
    profile = _get_profile(db, dataset, False)
    return {
        "quality_score": profile["quality_score"],
        "quality_issues": profile["quality_issues"],
        "missing_by_column": profile["missing_by_column"],
        "outliers": profile["outliers"],
        "overview": profile["overview"],
    }
