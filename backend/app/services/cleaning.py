"""Reusable data-cleaning engine.

Every operation is a pure function ``(df, params) -> (df, description)``.
The engine never mutates the original frame in place — callers persist the
result as a new "current" (transformed) parquet copy, preserving RAW → CLEANED
→ TRANSFORMED lineage.
"""
from __future__ import annotations

import re
from typing import Any, Callable

import numpy as np
import pandas as pd

from app.core.errors import ValidationError

_MISSING_STRATEGIES = {"mean", "median", "mode", "constant", "drop"}


def _snake(name: str) -> str:
    s = re.sub(r"[^\w\s]", "_", str(name)).strip()
    s = re.sub(r"[\s]+", "_", s)
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
    return re.sub(r"_+", "_", s).strip("_").lower()


def op_drop_duplicates(df: pd.DataFrame, params: dict) -> tuple[pd.DataFrame, str]:
    subset = params.get("subset") or None
    before = len(df)
    df = df.drop_duplicates(subset=subset).reset_index(drop=True)
    return df, f"Dropped {before - len(df)} duplicate rows."


def op_drop_missing_rows(df: pd.DataFrame, params: dict) -> tuple[pd.DataFrame, str]:
    subset = params.get("columns") or None
    before = len(df)
    df = df.dropna(subset=subset).reset_index(drop=True)
    return df, f"Dropped {before - len(df)} rows containing missing values."


def op_fill_missing(df: pd.DataFrame, params: dict) -> tuple[pd.DataFrame, str]:
    column = params.get("column")
    if column not in df.columns:
        raise ValidationError(f"Column '{column}' not found.")
    strategy = params.get("strategy", "mean")
    if strategy not in _MISSING_STRATEGIES:
        raise ValidationError(f"Unknown fill strategy '{strategy}'.")
    s = df[column]
    filled = int(s.isna().sum())
    if strategy == "mean":
        if not pd.api.types.is_numeric_dtype(s):
            raise ValidationError(f"Column '{column}' is not numeric; mean is invalid.")
        df[column] = s.fillna(s.mean())
    elif strategy == "median":
        if not pd.api.types.is_numeric_dtype(s):
            raise ValidationError(f"Column '{column}' is not numeric; median is invalid.")
        df[column] = s.fillna(s.median())
    elif strategy == "mode":
        mode = s.mode()
        df[column] = s.fillna(mode.iloc[0] if not mode.empty else "")
    elif strategy == "constant":
        df[column] = s.fillna(params.get("value"))
    elif strategy == "drop":
        df = df.dropna(subset=[column]).reset_index(drop=True)
    return df, f"Filled {filled} missing value(s) in '{column}' using {strategy}."


def op_drop_columns(df: pd.DataFrame, params: dict) -> tuple[pd.DataFrame, str]:
    cols = [c for c in params.get("columns", []) if c in df.columns]
    if not cols:
        raise ValidationError("No valid columns provided to drop.")
    df = df.drop(columns=cols)
    return df, f"Dropped {len(cols)} column(s): {', '.join(cols)}."


def op_rename_columns(df: pd.DataFrame, params: dict) -> tuple[pd.DataFrame, str]:
    mapping = {k: v for k, v in (params.get("mapping") or {}).items() if k in df.columns}
    if not mapping:
        raise ValidationError("No valid column renames provided.")
    df = df.rename(columns=mapping)
    return df, f"Renamed {len(mapping)} column(s)."


def op_standardize_names(df: pd.DataFrame, params: dict) -> tuple[pd.DataFrame, str]:
    new = [_snake(c) for c in df.columns]
    seen: dict[str, int] = {}
    for i, n in enumerate(new):
        if n in seen:
            seen[n] += 1
            new[i] = f"{n}_{seen[n]}"
        else:
            seen[n] = 0
    df.columns = new
    return df, "Standardized all column names to snake_case."


def op_convert_type(df: pd.DataFrame, params: dict) -> tuple[pd.DataFrame, str]:
    column = params.get("column")
    target = params.get("target")
    if column not in df.columns:
        raise ValidationError(f"Column '{column}' not found.")
    try:
        if target == "numeric":
            df[column] = pd.to_numeric(df[column], errors="coerce")
        elif target == "integer":
            df[column] = pd.to_numeric(df[column], errors="coerce").astype("Int64")
        elif target == "string":
            df[column] = df[column].astype(str)
        elif target == "datetime":
            df[column] = pd.to_datetime(df[column], errors="coerce")
        elif target == "boolean":
            df[column] = df[column].astype(bool)
        elif target == "category":
            df[column] = df[column].astype("category")
        else:
            raise ValidationError(f"Unsupported target type '{target}'.")
    except (ValueError, TypeError) as exc:
        raise ValidationError(f"Could not convert '{column}' to {target}: {exc}") from exc
    return df, f"Converted '{column}' to {target}."


def op_trim_whitespace(df: pd.DataFrame, params: dict) -> tuple[pd.DataFrame, str]:
    cols = params.get("columns") or [
        c for c in df.columns if pd.api.types.is_object_dtype(df[c])
    ]
    for c in cols:
        if c in df.columns and pd.api.types.is_object_dtype(df[c]):
            df[c] = df[c].astype(str).str.strip().replace({"nan": np.nan})
    return df, f"Trimmed whitespace in {len(cols)} text column(s)."


def op_clip_outliers(df: pd.DataFrame, params: dict) -> tuple[pd.DataFrame, str]:
    column = params.get("column")
    if column not in df.columns or not pd.api.types.is_numeric_dtype(df[column]):
        raise ValidationError(f"Column '{column}' must be numeric.")
    s = df[column]
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    if pd.isna(iqr) or iqr == 0:
        return df, f"No outliers clipped in '{column}' (zero IQR)."
    lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    clipped = int(((s < lower) | (s > upper)).sum())
    df[column] = s.clip(lower, upper)
    return df, f"Clipped {clipped} outlier(s) in '{column}' to IQR bounds."


REGISTRY: dict[str, Callable[[pd.DataFrame, dict], tuple[pd.DataFrame, str]]] = {
    "drop_duplicates": op_drop_duplicates,
    "drop_missing_rows": op_drop_missing_rows,
    "fill_missing": op_fill_missing,
    "drop_columns": op_drop_columns,
    "rename_columns": op_rename_columns,
    "standardize_columns": op_standardize_names,
    "convert_type": op_convert_type,
    "trim_whitespace": op_trim_whitespace,
    "clip_outliers": op_clip_outliers,
}

SUPPORTED_OPERATIONS = sorted(REGISTRY.keys())


def summarize(df: pd.DataFrame) -> dict:
    return {
        "row_count": int(len(df)),
        "column_count": int(df.shape[1]),
        "missing_values": int(df.isna().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "columns": [str(c) for c in df.columns],
    }


def apply_operations(
    df: pd.DataFrame, operations: list[dict]
) -> tuple[pd.DataFrame, list[dict]]:
    """Apply an ordered list of cleaning operations.

    Each operation is ``{"type": str, "params": {...}}``.
    Returns the transformed frame and a human-readable log.
    """
    log: list[dict] = []
    work = df.copy()
    for op in operations:
        op_type = op.get("type")
        params = op.get("params") or {}
        if op_type not in REGISTRY:
            raise ValidationError(f"Unsupported operation '{op_type}'.")
        rows_before, cols_before = work.shape
        work, description = REGISTRY[op_type](work, params)
        log.append(
            {
                "type": op_type,
                "params": params,
                "description": description,
                "rows_before": int(rows_before),
                "rows_after": int(work.shape[0]),
                "cols_before": int(cols_before),
                "cols_after": int(work.shape[1]),
            }
        )
    return work, log


def preview(df: pd.DataFrame, operations: list[dict]) -> dict:
    """Dry-run operations and return before/after comparison."""
    before = summarize(df)
    after_df, log = apply_operations(df, operations)
    after = summarize(after_df)
    return {
        "before": before,
        "after": after,
        "operations": log,
        "diff": {
            "rows_removed": before["row_count"] - after["row_count"],
            "columns_removed": before["column_count"] - after["column_count"],
            "missing_removed": before["missing_values"] - after["missing_values"],
            "duplicates_removed": before["duplicate_rows"] - after["duplicate_rows"],
        },
    }
