"""Shared FastAPI dependencies (auth, dataset ownership)."""
from __future__ import annotations

import pandas as pd
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import AuthError, NotFoundError, PermissionDeniedError
from app.core.security import decode_access_token
from app.database.session import get_db
from app.models import Dataset, User
from app.services import ingestion

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise AuthError("Missing authentication token.")
    try:
        payload = decode_access_token(credentials.credentials)
    except Exception as exc:  # noqa: BLE001
        raise AuthError("Invalid or expired token.") from exc
    user_id = payload.get("sub")
    user = db.get(User, int(user_id)) if user_id is not None else None
    if user is None or not user.is_active:
        raise AuthError("User not found or inactive.")
    return user


def get_owned_dataset(
    dataset_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Dataset:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise NotFoundError("Dataset not found.")
    if dataset.user_id != user.id:
        raise PermissionDeniedError("You do not have access to this dataset.")
    return dataset


def load_dataset_frame(dataset: Dataset) -> pd.DataFrame:
    """Load the current (possibly cleaned) working copy of a dataset."""
    return ingestion.load_current(dataset.id)
