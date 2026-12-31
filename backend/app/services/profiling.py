"""Automatic data profiling engine.

Produces a rich, JSON-serialisable profile for any tabular dataset: structure,
missing values, per-column statistics, outliers, identifier detection, date
detection and a correlation matrix.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from app.utils.dataframe import (
    categorical_columns,
    datetime_columns,
    numeric_columns,
    to_native,
    try_parse_datetimes,
)

_ID_NAME_HINTS = ("id", "code", "key", "number", "no", "uuid", "zip", "sku")


def _kind(series: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"
    if pd.api.types.is_numeric_dtype(series):
        return "numeric"
    return "categorical"


def _is_identifier(name: str, series: pd.Series) -> bool:
    n = len(series)
    if n == 0:
        return False
    unique_ratio = series.nunique(dropna=True) / max(n, 1)
    lower = name.lower()
    name_hint = any(h in lower.split("_") or lower.endswith(h) for h in _ID_NAME_HINTS)
    # Numeric or string column that is (almost) fully unique AND looks like an id.
    if unique_ratio > 0.95 and (name_hint or not pd.api.types.is_float_dtype(series)):
        if pd.api.types.is_integer_dtype(series) or pd.api.types.is_object_dtype(series):
            return True
    return False


def profile_dataframe(df: pd.DataFrame, max_corr: int = 25) -> dict:
    n_rows = int(len(df))
    n_cols = int(df.shape[1])
    total_cells = max(n_rows * n_cols, 1)

    duplicate_rows = int(df.duplicated().sum())
    duplicate_pct = round(duplicate_rows / n_rows * 100, 2) if n_rows else 0.0

    detected_dates = set(try_parse_datetimes(df))
    numeric_cols = numeric_columns(df)
    cat_cols = categorical_columns(df)
    date_cols = datetime_columns(df) + [c for c in detected_dates if c not in datetime_columns(df)]

    columns: list[dict] = []
    missing_list: list[dict] = []
    outliers: list[dict] = []
    identifiers: list[str] = []

    for col in df.columns:
        s = df[col]
        missing = int(s.isna().sum())
        missing_pct = round(missing / n_rows * 100, 2) if n_rows else 0.0
        info: dict = {
            "name": str(col),
            "dtype": str(s.dtype),
            "kind": _kind(s),
            "missing_count": missing,
            "missing_pct": missing_pct,
            "unique_count": int(s.nunique(dropna=True)),
            "samples": to_native(s.dropna().head(5).tolist()),
        }

        if col in numeric_cols:
            desc = s.describe()
            info.update(
                {
                    "min": to_native(desc.get("min")),
                    "max": to_native(desc.get("max")),
                    "mean": to_native(desc.get("mean")),
                    "median": to_native(s.median()),
                    "std": to_native(desc.get("std")),
                    "q25": to_native(desc.get("25%")),
                    "q75": to_native(desc.get("75%")),
                }
            )
            # IQR outlier detection
            q1, q3 = s.quantile(0.25), s.quantile(0.75)
            iqr = q3 - q1
            if pd.notna(iqr) and iqr > 0:
                lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
                mask = (s < lower) | (s > upper)
                cnt = int(mask.sum())
                if cnt:
                    outliers.append(
                        {
                            "column": str(col),
                            "method": "IQR",
                            "outlier_count": cnt,
                            "outlier_pct": round(cnt / max(s.notna().sum(), 1) * 100, 2),
                            "lower_bound": to_native(lower),
                            "upper_bound": to_native(upper),
                        }
                    )
        elif col in cat_cols or col in date_cols:
            top = s.astype(str).value_counts().head(5)
            info["top_values"] = [
                {"value": str(k), "count": int(v)} for k, v in top.items()
            ]
            if col in date_cols:
                info["kind"] = "datetime"

        if _is_identifier(str(col), s):
            identifiers.append(str(col))
            info["is_identifier"] = True

        columns.append(info)
        if missing > 0:
            missing_list.append(
                {"column": str(col), "missing_count": missing, "missing_pct": missing_pct}
            )

    missing_list.sort(key=lambda x: x["missing_count"], reverse=True)
    outliers.sort(key=lambda x: x["outlier_count"], reverse=True)

    # --- correlation matrix ---
    correlation = _correlation(df, numeric_cols, max_corr)

    # --- quality score ---
    quality_score, issues = _quality_assessment(
        df, columns, duplicate_pct, missing_list, identifiers
    )

    return to_native(
        {
            "overview": {
                "row_count": n_rows,
                "column_count": n_cols,
                "duplicate_rows": duplicate_rows,
                "duplicate_pct": duplicate_pct,
                "total_missing": int(df.isna().sum().sum()),
                "missing_pct": round(float(df.isna().sum().sum()) / total_cells * 100, 2),
                "memory_bytes": int(df.memory_usage(deep=True).sum()),
                "numeric_columns": len(numeric_cols),
                "categorical_columns": len(cat_cols),
                "datetime_columns": len(date_cols),
            },
            "columns": columns,
            "missing_by_column": missing_list,
            "outliers": outliers,
            "identifier_columns": identifiers,
            "datetime_columns": date_cols,
            "numeric_columns": numeric_cols,
            "categorical_columns": cat_cols,
            "correlation": correlation,
            "quality_score": quality_score,
            "quality_issues": issues,
        }
    )


def _correlation(df: pd.DataFrame, numeric_cols: list[str], max_corr: int) -> dict:
    cols = numeric_cols[:max_corr]
    if len(cols) < 2:
        return {"columns": cols, "matrix": []}
    corr = df[cols].corr(numeric_only=True).round(4)
    matrix = corr.fillna(0).values.tolist()
    return {"columns": cols, "matrix": matrix}


def _quality_assessment(
    df: pd.DataFrame,
    columns: list[dict],
    duplicate_pct: float,
    missing_list: list[dict],
    identifiers: list[str],
) -> tuple[int, list[dict]]:
    issues: list[dict] = []
    score = 100.0

    if duplicate_pct > 0:
        penalty = min(duplicate_pct, 25)
        score -= penalty
        issues.append(
            {
                "severity": "high" if duplicate_pct > 5 else "medium",
                "category": "duplicates",
                "message": f"{duplicate_pct}% duplicate rows detected.",
            }
        )

    for m in missing_list:
        if m["missing_pct"] >= 50:
            score -= 3
            issues.append(
                {
                    "severity": "high",
                    "category": "missing",
                    "column": m["column"],
                    "message": f"{m['missing_pct']}% of '{m['column']}' is missing.",
                }
            )
        elif m["missing_pct"] >= 5:
            score -= 1
            issues.append(
                {
                    "severity": "medium",
                    "category": "missing",
                    "column": m["column"],
                    "message": f"{m['missing_pct']}% of '{m['column']}' is missing.",
                }
            )

    constant_cols = [c["name"] for c in columns if c["unique_count"] <= 1]
    if constant_cols:
        score -= min(len(constant_cols), 5)
        issues.append(
            {
                "severity": "low",
                "category": "constant",
                "message": f"{len(constant_cols)} constant column(s): {', '.join(constant_cols[:5])}.",
            }
        )

    if identifiers:
        issues.append(
            {
                "severity": "info",
                "category": "identifiers",
                "message": f"Potential identifier columns: {', '.join(identifiers[:5])}.",
            }
        )

    return int(max(round(score), 0)), issues
