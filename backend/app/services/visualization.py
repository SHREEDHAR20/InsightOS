"""Automatic visualization engine: recommends charts and builds chart data."""
from __future__ import annotations

import numpy as np
import pandas as pd

from app.core.errors import ValidationError
from app.services import analytics
from app.utils.dataframe import numeric_columns, to_native

CHART_TYPES = {
    "bar",
    "hbar",
    "line",
    "area",
    "pie",
    "donut",
    "scatter",
    "histogram",
    "box",
    "heatmap",
}


def _first(lst):
    return lst[0] if lst else None


def suggest_charts(df: pd.DataFrame) -> list[dict]:
    """Recommend meaningful charts based on inferred column roles."""
    roles = analytics.infer_roles(df)
    suggestions: list[dict] = []

    revenue = _first(roles.get("revenue") or [])
    profit = _first(roles.get("profit") or [])
    date_col = roles.get("primary_date")
    group_candidates = roles.get("group_candidates") or []
    numeric = roles.get("numeric") or []

    for group in group_candidates[:3]:
        if revenue:
            suggestions.append(
                {
                    "chart_type": "bar",
                    "x": group,
                    "y": revenue,
                    "aggregation": "sum",
                    "title": f"{revenue} by {group}",
                    "reason": f"'{group}' is categorical and '{revenue}' is a revenue-like metric.",
                }
            )
        else:
            suggestions.append(
                {
                    "chart_type": "pie",
                    "x": group,
                    "y": None,
                    "aggregation": "count",
                    "title": f"Distribution of {group}",
                    "reason": f"'{group}' has a small number of categories.",
                }
            )

    if date_col:
        suggestions.append(
            {
                "chart_type": "line",
                "x": date_col,
                "y": revenue or _first(numeric),
                "aggregation": "sum" if revenue else "mean",
                "title": f"{revenue or 'Trend'} over time",
                "reason": f"'{date_col}' is a date column; time series trends are appropriate.",
            }
        )

    if len(numeric) >= 1:
        suggestions.append(
            {
                "chart_type": "histogram",
                "x": revenue or numeric[0],
                "y": None,
                "aggregation": "count",
                "title": f"Distribution of {revenue or numeric[0]}",
                "reason": "Numeric distribution is useful for spotting skew/outliers.",
            }
        )
    if len(numeric) >= 2:
        suggestions.append(
            {
                "chart_type": "scatter",
                "x": numeric[0],
                "y": numeric[1] if revenue == numeric[0] else revenue or numeric[1],
                "aggregation": None,
                "title": f"{numeric[0]} vs {numeric[1]}",
                "reason": "Two numeric columns allow relationship analysis.",
            }
        )
    if len([c for c in numeric]) >= 2:
        suggestions.append(
            {
                "chart_type": "heatmap",
                "x": None,
                "y": None,
                "aggregation": None,
                "title": "Correlation matrix",
                "reason": "Correlation heatmap of numeric columns.",
            }
        )
    if profit and revenue:
        suggestions.append(
            {
                "chart_type": "box",
                "x": _first(group_candidates),
                "y": profit,
                "aggregation": None,
                "title": f"{profit} distribution by {_first(group_candidates) or 'group'}",
                "reason": "Box plots reveal spread and outliers per category.",
            }
        )
    return suggestions


def build_chart(df: pd.DataFrame, spec: dict) -> dict:
    chart_type = (spec.get("chart_type") or "bar").lower()
    if chart_type not in CHART_TYPES:
        raise ValidationError(f"Unsupported chart type '{chart_type}'.")
    title = spec.get("title") or ""
    x = spec.get("x")
    y = spec.get("y")
    agg = spec.get("aggregation") or "count"
    filters = spec.get("filters")

    from app.services.query_engine import _apply_filters  # local import to avoid cycle

    work = _apply_filters(df, filters)
    x_label, y_label = x, y or agg

    if chart_type == "histogram":
        if not x or x not in work.columns:
            raise ValidationError("Histogram requires a numeric 'x' column.")
        num = pd.to_numeric(work[x], errors="coerce").dropna()
        counts, edges = np.histogram(num, bins=20)
        data = [
            {"name": f"{edges[i]:.2f}–{edges[i + 1]:.2f}", "value": int(counts[i])}
            for i in range(len(counts))
        ]
        return _wrap(chart_type, title or f"Histogram of {x}", data, x_label, "count")

    if chart_type == "heatmap":
        corr = analytics.correlation_matrix(work)
        return _wrap(
            chart_type,
            title or "Correlation matrix",
            corr["matrix"],
            None,
            None,
            extra={"columns": corr["columns"]},
        )

    if chart_type == "scatter":
        if not x or not y or x not in work.columns or y not in work.columns:
            raise ValidationError("Scatter requires numeric 'x' and 'y' columns.")
        sub = work[[x, y]].apply(pd.to_numeric, errors="coerce").dropna().head(2000)
        data = [{"x": to_native(a), "y": to_native(b)} for a, b in sub.itertuples(index=False)]
        return _wrap(chart_type, title or f"{y} vs {x}", data, x, y)

    if chart_type == "box":
        if not y or y not in work.columns:
            raise ValidationError("Box plot requires a numeric 'y' column.")
        groups = work.groupby(x)[y] if x and x in work.columns else None
        if groups is not None:
            data = [
                {
                    "name": str(name),
                    "min": to_native(g.min()),
                    "q1": to_native(g.quantile(0.25)),
                    "median": to_native(g.median()),
                    "q3": to_native(g.quantile(0.75)),
                    "max": to_native(g.max()),
                }
                for name, g in list(groups)[:20]
            ]
        else:
            s = pd.to_numeric(work[y], errors="coerce")
            data = [
                {
                    "name": y,
                    "min": to_native(s.min()),
                    "q1": to_native(s.quantile(0.25)),
                    "median": to_native(s.median()),
                    "q3": to_native(s.quantile(0.75)),
                    "max": to_native(s.max()),
                }
            ]
        return _wrap(chart_type, title or f"Box plot of {y}", data, x, y)

    # bar / hbar / line / area / pie / donut -> grouped aggregation
    if not x or x not in work.columns:
        raise ValidationError(f"{chart_type} chart requires an 'x' column.")
    if y and y in work.columns:
        grouped = work.groupby(x)[y].agg(_agg_fn(agg)).sort_values(ascending=False)
    else:
        grouped = work[x].astype(str).value_counts()
    grouped = grouped.head(int(spec.get("top_n", 25)))
    data = [{"name": str(k), "value": to_native(v)} for k, v in grouped.items()]
    return _wrap(chart_type, title or f"{y or 'count'} by {x}", data, x_label, y_label)


def _agg_fn(agg: str):
    mapping = {"count": "count", "sum": "sum", "mean": "mean", "median": "median",
               "min": "min", "max": "max", "nunique": "nunique"}
    return mapping.get(agg, "count")


def _wrap(chart_type, title, data, x_label, y_label, extra=None):
    out = {
        "chart_type": chart_type,
        "title": title,
        "x_label": x_label,
        "y_label": y_label,
        "data": to_native(data),
    }
    if extra:
        out.update(extra)
    return out
