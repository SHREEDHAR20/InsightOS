"""Filesystem storage for uploaded datasets and processed parquet copies."""
from __future__ import annotations

from pathlib import Path

from app.core.config import settings

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}
ALLOWED_CONTENT_PREFIXES = (
    "text/",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/octet-stream",
    "application/csv",
)


def ensure_storage() -> None:
    for p in (settings.uploads_path, settings.datasets_path, settings.reports_path):
        p.mkdir(parents=True, exist_ok=True)


def dataset_dir(dataset_id: str) -> Path:
    """Working directory holding parquet copies for a dataset."""
    d = settings.datasets_path / dataset_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def raw_upload_dir(user_id: int, dataset_id: str) -> Path:
    d = settings.uploads_path / str(user_id) / dataset_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def raw_parquet_path(dataset_id: str) -> Path:
    return dataset_dir(dataset_id) / "raw.parquet"


def current_parquet_path(dataset_id: str) -> Path:
    return dataset_dir(dataset_id) / "current.parquet"


def resolve_relative(rel_path: str) -> Path:
    """Resolve a stored relative path safely inside the storage root."""
    root = settings.storage_path.resolve()
    target = (root / rel_path).resolve()
    if root not in target.parents and target != root:
        raise ValueError("Path escapes storage root")
    return target


def relative_to_storage(path: Path | str) -> str:
    root = settings.storage_path.resolve()
    p = Path(path).resolve()
    return str(p.relative_to(root))
