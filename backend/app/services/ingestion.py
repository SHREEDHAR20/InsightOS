"""Dataset ingestion: validate, parse and persist uploaded CSV / Excel files."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from app.core.errors import ProcessingError, ValidationError
from app.core.logging_conf import get_logger
from app.services import storage
from app.utils.dataframe import write_parquet

logger = get_logger(__name__)

_ENCODINGS = ("utf-8", "utf-8-sig", "latin1", "cp1252", "utf-16")


def validate_upload(filename: str, size_bytes: int) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in storage.ALLOWED_EXTENSIONS:
        raise ValidationError(
            f"Unsupported file type '{ext or 'unknown'}'. Allowed: CSV, XLSX, XLS."
        )
    max_bytes = 200 * 1024 * 1024  # placeholder; overwritten by caller
    from app.core.config import settings

    max_bytes = settings.max_upload_mb * 1024 * 1024
    if size_bytes > max_bytes:
        raise ValidationError(
            f"File too large ({size_bytes / 1e6:.1f} MB). Limit is "
            f"{settings.max_upload_mb} MB."
        )
    if size_bytes == 0:
        raise ValidationError("Uploaded file is empty.")
    return ext.lstrip(".")


def _read_csv(path: Path) -> pd.DataFrame:
    last_error: Exception | None = None
    for enc in _ENCODINGS:
        try:
            df = pd.read_csv(path, encoding=enc, low_memory=False)
            if df.shape[1] == 0:
                raise ProcessingError("CSV has no columns.")
            return df
        except UnicodeDecodeError as exc:  # try next encoding
            last_error = exc
            continue
        except pd.errors.EmptyDataError as exc:
            raise ProcessingError("CSV file is empty or malformed.") from exc
        except pd.errors.ParserError as exc:
            raise ProcessingError(f"Could not parse CSV: {exc}") from exc
    raise ProcessingError(f"Could not decode CSV with any known encoding: {last_error}")


def _read_excel(path: Path) -> pd.DataFrame:
    try:
        engine = "xlrd" if path.suffix.lower() == ".xls" else "openpyxl"
        return pd.read_excel(path, engine=engine)
    except Exception as exc:  # noqa: BLE001
        raise ProcessingError(f"Could not read Excel file: {exc}") from exc


def parse_file(path: Path) -> pd.DataFrame:
    ext = path.suffix.lower()
    if ext == ".csv":
        df = _read_csv(path)
    elif ext in (".xlsx", ".xls"):
        df = _read_excel(path)
    else:
        raise ValidationError(f"Unsupported extension {ext}")
    if df.empty:
        raise ProcessingError("The dataset contains no rows.")
    df = _sanitize_columns(df)
    return df


def _sanitize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Strip whitespace from column names and de-duplicate collisions."""
    seen: dict[str, int] = {}
    new_cols: list[str] = []
    for raw in df.columns:
        name = str(raw).strip()
        if not name:
            name = "unnamed"
        if name in seen:
            seen[name] += 1
            name = f"{name}_{seen[name]}"
        else:
            seen[name] = 0
        new_cols.append(name)
    df.columns = new_cols
    return df


def ingest(user_id: int, dataset_id: str, filename: str, content: bytes) -> dict:
    """Persist the raw file and a canonical parquet copy. Returns metadata."""
    ext = validate_upload(filename, len(content))

    upload_dir = storage.raw_upload_dir(user_id, dataset_id)
    raw_file = upload_dir / f"original.{ext}"
    raw_file.write_bytes(content)

    df = parse_file(raw_file)
    write_parquet(df, storage.raw_parquet_path(dataset_id))
    # current == raw until the user runs cleaning
    write_parquet(df, storage.current_parquet_path(dataset_id))

    meta = {
        "file_type": ext,
        "size_bytes": len(content),
        "row_count": int(len(df)),
        "column_count": int(df.shape[1]),
        "raw_path": storage.relative_to_storage(storage.raw_parquet_path(dataset_id)),
        "current_path": storage.relative_to_storage(storage.current_parquet_path(dataset_id)),
    }
    logger.info("Ingested dataset %s (%d rows, %d cols)", dataset_id, len(df), df.shape[1])
    return meta


def load_current(dataset_id: str) -> pd.DataFrame:
    path = storage.resolve_relative(storage.relative_to_storage(storage.current_parquet_path(dataset_id)))
    return pd.read_parquet(path)


def load_raw(dataset_id: str) -> pd.DataFrame:
    path = storage.resolve_relative(storage.relative_to_storage(storage.raw_parquet_path(dataset_id)))
    return pd.read_parquet(path)
