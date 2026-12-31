"""Dataset management routes."""
from __future__ import annotations

import shutil

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_dataset
from app.core.errors import ValidationError
from app.core.config import settings
from app.database.session import get_db
from app.models import Dataset, User
from app.schemas import DatasetOut, DatasetUpdate, PreviewResponse
from app.services import datasets as dataset_service
from app.services import storage
from app.utils.dataframe import dataframe_page

router = APIRouter(prefix="/datasets", tags=["datasets"])


@router.post("/upload", response_model=DatasetOut, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
    name: str | None = Form(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Dataset:
    if not file.filename:
        raise ValidationError("A file is required.")
    content = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise ValidationError(
            f"File too large ({len(content)/1e6:.1f} MB). Limit is {settings.max_upload_mb} MB."
        )
    return dataset_service.create_from_upload(db, user, name or file.filename, file.filename, content)


@router.get("", response_model=list[DatasetOut])
def list_datasets(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> list[Dataset]:
    return dataset_service.list_for_user(db, user)


@router.get("/{dataset_id}", response_model=DatasetOut)
def get_dataset(dataset: Dataset = Depends(get_owned_dataset)) -> Dataset:
    return dataset


@router.patch("/{dataset_id}", response_model=DatasetOut)
def update_dataset(
    payload: DatasetUpdate,
    dataset: Dataset = Depends(get_owned_dataset),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Dataset:
    if payload.name is not None:
        dataset.name = payload.name
    if payload.description is not None:
        dataset.description = payload.description
    db.commit()
    db.refresh(dataset)
    dataset_service.record_activity(db, dataset.id, user.id, "rename", f"Renamed to {dataset.name}")
    return dataset


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(
    dataset: Dataset = Depends(get_owned_dataset),
    db: Session = Depends(get_db),
) -> None:
    shutil.rmtree(storage.dataset_dir(dataset.id), ignore_errors=True)
    shutil.rmtree(settings.uploads_path / str(dataset.user_id) / dataset.id, ignore_errors=True)
    db.delete(dataset)
    db.commit()


@router.get("/{dataset_id}/preview", response_model=PreviewResponse)
def preview_dataset(
    page: int = 1,
    page_size: int = 50,
    dataset: Dataset = Depends(get_owned_dataset),
) -> dict:
    df = dataset_service.load_frame(dataset)
    return dataframe_page(df, page, page_size)
