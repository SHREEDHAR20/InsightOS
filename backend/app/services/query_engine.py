"""Controlled analytical query layer.

This is the *only* thing the AI Copilot is allowed to trigger.  The LLM
produces a structured plan (JSON) referencing a whitelisted set of operations;
this engine validates every column/operation against the real dataset schema
and executes it with pandas.  Arbitrary Python or SQL is never executed.
"""
from __future__ import annotations

import pandas as pd

from app.core.errors import ValidationError
from app.services import analytics
from app.utils.dataframe import numeric_columns, to_native
from app.utils.dataframe import categorical_columns, try_parse_datetimes

AGGREGATIONS = {"sum", "mean", "median", "min", "max", "count", "nunique", "std"}
FREQUENCIES = {"D": "daily", "W": "weekly", "M": "monthly", "Q": "quarterly", "Y": "yearly"}
FILTER_OPS = {"eq", "ne", "gt", "gte", "lt", "lte", "in", "contains", "between"}

SUPPORTED_OPERATIONS = [
    "aggregate",
    "timeseries",
    "top_n",
    "describe",
    "distribution",
    "correlation",
    "kpis",
    "summary",
    "filter",
]


def _require_columns(df: pd.DataFrame, columns: list[str]) -> None:
    for c in columns:
        if c and c not in df.columns:
            raise ValidationError(f"Unknown column '{c}'.")


def _apply_filters(df: pd.DataFrame, filters: list[dict] | None) -> pd.DataFrame:
    if not filters:
        return df
    work = df
    for f in filters:
        col = f.get("column")
        op = f.get("op", "eq")
        val = f.get("value")
        _require_columns(work, [col])
        if op not in FILTER_OPS:
            raise ValidationError(f"Unsupported filter operator '{op}'.")
        s = work[col]
        if op == "eq":
            work = work[s == val]
        elif op == "ne":
            work = work[s != val]
        elif op == "gt":
            work = work[pd.to_numeric(s, errors="coerce") > val]
        elif op == "gte":
            work = work[pd.to_numeric(s, errors="coerce") >= val]
        elif op == "lt":
            work = work[pd.to_numeric(s, errors="coerce") < val]
        elif op == "lte":
            work = work[pd.to_numeric(s, errors="coerce") <= val]
        elif op == "in":
            values = val if isinstance(val, list) else [val]
            work = work[s.isin(values)]
        elif op == "contains":
            work = work[s.astype(str).str.contains(str(val), case=False, na=False)]
        elif op == "between":
            if not isinstance(val, list) or len(val) != 2:
                raise ValidationError("'between' requires a [min, max] value.")
            num = pd.to_numeric(s, errors="coerce")
            work = work[(num >= val[0]) & (num <= val[1])]
    return work


def _metric_series(df: pd.DataFrame, metric: str, agg: str):
    _require_columns(df, [metric])
    s = df[metric]
    if agg == "count":
        return s.count()
    if agg == "nunique":
        return s.nunique()
    if agg not in AGGREGATIONS:
        raise ValidationError(f"Unsupported aggregation '{agg}'.")
    if agg in {"sum", "mean", "median", "std"} and not pd.api.types.is_numeric_dtype(s):
        s = pd.to_numeric(s, errors="coerce")
    return getattr(s, agg)()


def execute_plan(df: pd.DataFrame, plan: dict) -> dict:
    op = plan.get("operation")
    params = plan.get("params") or {}
    if op not in SUPPORTED_OPERATIONS:
        raise ValidationError(f"Unsupported operation '{op}'.")
    return _OPS[op](df, params)


def _op_summary(df: pd.DataFrame, params: dict) -> dict:
    return {
        "row_count": int(len(df)),
        "column_count": int(df.shape[1]),
        "columns": [str(c) for c in df.columns],
        "numeric_columns": numeric_columns(df),
        "categorical_columns": categorical_columns(df)[:30],
        "datetime_columns": try_parse_datetimes(df),
    }


def _op_kpis(df: pd.DataFrame, params: dict) -> dict:
    return {"kpis": analytics.generate_kpis(df)}


def _op_describe(df: pd.DataFrame, params: dict) -> dict:
    col = params.get("column")
    _require_columns(df, [col])
    if pd.api.types.is_numeric_dtype(df[col]):
        return analytics.numeric_summary(df, col)
    return analytics.categorical_summary(df, col)


def _op_distribution(df: pd.DataFrame, params: dict) -> dict:
    col = params.get("column")
    _require_columns(df, [col])
    if pd.api.types.is_numeric_dtype(df[col]):
        return analytics.numeric_summary(df, col)["distribution"] and analytics.numeric_summary(df, col)
    return analytics.categorical_summary(df, col, top_n=int(params.get("top_n", 15)))


def _op_correlation(df: pd.DataFrame, params: dict) -> dict:
    cols = params.get("columns")
    if cols:
        _require_columns(df, cols)
        sub = df[cols]
        corr = sub.corr(numeric_only=True).round(4).fillna(0)
        return {"columns": cols, "matrix": corr.values.tolist()}
    return analytics.correlation_matrix(df)


def _op_aggregate(df: pd.DataFrame, params: dict) -> dict:
    df = _apply_filters(df, params.get("filters"))
    by = params.get("group_by")
    metric = params.get("metric")
    agg = params.get("agg", "sum")
    top_n = int(params.get("top_n", 20))
    if not by:
        # single scalar aggregate
        if metric:
            value = _metric_series(df, metric, agg)
            return {"operation": "aggregate", "metric": metric, "agg": agg,
                    "value": to_native(value)}
        return {"operation": "aggregate", "record_count": int(len(df))}
    _require_columns(df, [by])
    res = analytics.group_aggregate(df, by, metric, agg, top_n=top_n)
    res["operation"] = "aggregate"
    return res


def _op_top_n(df: pd.DataFrame, params: dict) -> dict:
    df = _apply_filters(df, params.get("filters"))
    by = params.get("group_by")
    metric = params.get("metric")
    if not by:
        raise ValidationError("'top_n' requires a group_by column.")
    _require_columns(df, [by])
    res = analytics.group_aggregate(df, by, metric, params.get("agg", "sum"),
                                    top_n=int(params.get("n", params.get("top_n", 10))))
    res["operation"] = "top_n"
    return res


def _op_timeseries(df: pd.DataFrame, params: dict) -> dict:
    df = _apply_filters(df, params.get("filters"))
    date_col = params.get("date_column")
    _require_columns(df, [date_col])
    res = analytics.timeseries(
        df,
        date_col,
        params.get("metric"),
        params.get("freq", "M"),
        params.get("agg", "sum"),
    )
    res["operation"] = "timeseries"
    return res


def _op_filter(df: pd.DataFrame, params: dict) -> dict:
    filtered = _apply_filters(df, params.get("filters"))
    return {
        "operation": "filter",
        "matched_rows": int(len(filtered)),
        "total_rows": int(len(df)),
        "matched_pct": round(len(filtered) / max(len(df), 1) * 100, 2),
    }


_OPS = {
    "summary": _op_summary,
    "kpis": _op_kpis,
    "describe": _op_describe,
    "distribution": _op_distribution,
    "correlation": _op_correlation,
    "aggregate": _op_aggregate,
    "top_n": _op_top_n,
    "timeseries": _op_timeseries,
    "filter": _op_filter,
}


def plan_schema_hint() -> dict:
    return {
        "operations": SUPPORTED_OPERATIONS,
        "aggregations": sorted(AGGREGATIONS),
        "frequencies": list(FREQUENCIES.keys()),
        "filter_ops": sorted(FILTER_OPS),
    }
