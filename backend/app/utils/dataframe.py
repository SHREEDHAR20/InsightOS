"""DataFrame helpers shared by all services."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pyarrow as pa


def read_parquet_dir(path: str | Path) -> pd.DataFrame:
    """Read every parquet part inside a directory (Spark output) or a single file."""
    p = Path(path)
    if p.is_file():
        return pd.read_parquet(p)
    files = sorted(p.glob("*.parquet")) + sorted(p.glob("part-*.parquet"))
    files = [f for f in dict.fromkeys(files) if f.is_file()]
    if not files:
        raise FileNotFoundError(f"No parquet files found in {path}")
    return pd.concat((pd.read_parquet(f) for f in files), ignore_index=True)


def write_parquet(df: pd.DataFrame, path: str | Path) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    try:
        df.to_parquet(p, index=False)
        return
    except (pa.ArrowException, ValueError):
        # Arrow cannot infer a single type for object columns that mix
        # incompatible values (e.g. an id column holding both 536365 and
        # "C536379"). Persist those columns as strings so uploads and cleaning
        # never fail on such data; the values themselves are left unchanged.
        safe = df.copy()
        for col in safe.columns:
            if safe[col].dtype == object:
                safe[col] = safe[col].astype("string")
        safe.to_parquet(p, index=False)


def to_native(obj: Any) -> Any:
    """Recursively convert numpy / pandas scalars into JSON-serialisable types."""
    if obj is None:
        return None
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        f = float(obj)
        return None if math.isnan(f) or math.isinf(f) else f
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, float):
        return None if math.isnan(obj) or math.isinf(obj) else obj
    if isinstance(obj, (pd.Timestamp,)):
        return obj.isoformat()
    if isinstance(obj, np.datetime64):
        return pd.Timestamp(obj).isoformat()
    if isinstance(obj, dict):
        return {str(k): to_native(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_native(v) for v in obj]
    if isinstance(obj, pd.Series):
        return [to_native(v) for v in obj.tolist()]
    if isinstance(obj, np.ndarray):
        return [to_native(v) for v in obj.tolist()]
    return obj


def is_numeric(series: pd.Series) -> bool:
    return pd.api.types.is_numeric_dtype(series)


def is_datetime(series: pd.Series) -> bool:
    return pd.api.types.is_datetime64_any_dtype(series)


def is_categorical(series: pd.Series) -> bool:
    return (
        pd.api.types.is_object_dtype(series)
        or pd.api.types.is_string_dtype(series)
        or isinstance(series.dtype, pd.CategoricalDtype)
        or pd.api.types.is_bool_dtype(series)
    )


def numeric_columns(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if is_numeric(df[c]) and not is_datetime(df[c])]


def datetime_columns(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if is_datetime(df[c])]


def categorical_columns(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if is_categorical(df[c])]


def try_parse_datetimes(df: pd.DataFrame, threshold: float = 0.7) -> list[str]:
    """Detect object columns that are overwhelmingly parseable as dates.

    Returns the names of those columns *without* mutating the frame.
    """
    detected: list[str] = []
    for col in categorical_columns(df):
        sample = df[col].dropna()
        if sample.empty:
            continue
        sample = sample.astype(str).head(200)
        # Skip obvious identifiers / long text
        if sample.str.len().max() > 40:
            continue
        parsed = pd.to_datetime(sample, errors="coerce", utc=False)
        if parsed.notna().mean() >= threshold:
            detected.append(col)
    return detected


def dataframe_page(df: pd.DataFrame, page: int, page_size: int) -> dict[str, Any]:
    page = max(page, 1)
    page_size = min(max(page_size, 1), 500)
    total = len(df)
    start = (page - 1) * page_size
    chunk = df.iloc[start : start + page_size]
    records = chunk.replace({np.nan: None}).to_dict(orient="records")
    return {
        "columns": [str(c) for c in df.columns],
        "rows": to_native(records),
        "page": page,
        "page_size": page_size,
        "total_rows": int(total),
        "total_pages": int(math.ceil(total / page_size)) if page_size else 0,
    }
