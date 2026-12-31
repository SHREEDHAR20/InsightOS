"""Automated business analytics engine (dataset agnostic).

Infers semantic roles from column names/types, computes numerical, categorical,
time-series and relationship analytics, and generates documented KPIs.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from app.core.errors import ValidationError
from app.utils.dataframe import (
    categorical_columns,
    datetime_columns,
    numeric_columns,
    to_native,
    try_parse_datetimes,
)

# --- semantic name patterns (lower-case substring match) ---
SEMANTIC_PATTERNS: dict[str, tuple[str, ...]] = {
    "revenue": ("sales", "revenue", "turnover", "gmv", "amount", "income", "value"),
    "profit": ("profit", "margin", "benefit", "earning", "net"),
    "cost": ("cost", "expense", "spend"),
    "quantity": ("quantity", "qty", "units", "volume", "count"),
    "discount": ("discount", "markdown"),
    "order_id": ("order_id", "orderid", "ordernumber", "order_no"),
    "customer_id": ("customer_id", "customerid", "client_id", "user_id", "cust_id"),
    "customer": ("customer", "client", "buyer"),
    "product": ("product", "item", "sku", "article"),
    "segment": ("segment", "tier", "group", "class"),
    "date": ("date", "time", "month", "year", "day", "period"),
    "late": ("late", "delay", "overdue"),
    "shipping": ("shipping", "shipment", "delivery", "lead_time"),
    "geo": ("region", "market", "country", "state", "city", "location", "zone"),
    "status": ("status", "state", "flag"),
}

_GROUP_CARDINALITY_MAX = 50


def infer_roles(df: pd.DataFrame) -> dict[str, list[str] | str | None]:
    numeric = numeric_columns(df)
    dates = datetime_columns(df) + [c for c in try_parse_datetimes(df) if c not in datetime_columns(df)]
    cats = [c for c in categorical_columns(df) if c not in dates]

    roles: dict[str, list[str]] = {k: [] for k in SEMANTIC_PATTERNS}
    for col in df.columns:
        low = str(col).lower()
        for role, patterns in SEMANTIC_PATTERNS.items():
            if any(p in low for p in patterns):
                roles[role].append(str(col))

    # keep only metric roles that are actually numeric
    for role in ("revenue", "profit", "cost", "quantity", "discount"):
        roles[role] = [c for c in roles[role] if c in numeric]

    # group-by candidates: low-cardinality categorical columns
    group_candidates = [
        c
        for c in cats
        if df[c].nunique(dropna=True) <= _GROUP_CARDINALITY_MAX
    ]
    geo = [c for c in roles["geo"] if c in cats] or [
        c for c in cats if df[c].nunique(dropna=True) <= _GROUP_CARDINALITY_MAX and "countr" in c.lower()
    ]

    primary_date = (dates[0] if dates else None) or _first(roles["date"] if isinstance(roles["date"], list) else [])

    return to_native(
        {
            "numeric": numeric,
            "categorical": cats,
            "datetime": dates,
            "revenue": roles["revenue"],
            "profit": roles["profit"],
            "cost": roles["cost"],
            "quantity": roles["quantity"],
            "discount": roles["discount"],
            "order_id": _match_col(df, roles["order_id"]),
            "customer_id": _match_col(df, roles["customer_id"]),
            "customer": _match_col(df, roles["customer"]),
            "product": _match_col(df, roles["product"]),
            "segment": _match_col(df, roles["segment"]),
            "late": _match_col(df, roles["late"]),
            "shipping": roles["shipping"],
            "geo": geo,
            "group_candidates": group_candidates,
            "primary_date": primary_date,
        }
    )


def _first(lst):
    return lst[0] if lst else None


def _match_col(df: pd.DataFrame, candidates: list[str]) -> str | None:
    for c in candidates:
        if c in df.columns:
            return c
    return None


# --------------------------------------------------------------------------- #
# Numerical / categorical / time-series analytics
# --------------------------------------------------------------------------- #
def numeric_summary(df: pd.DataFrame, column: str) -> dict:
    if column not in df.columns:
        raise ValidationError(f"Column '{column}' not found.")
    s = pd.to_numeric(df[column], errors="coerce").dropna()
    if s.empty:
        raise ValidationError(f"Column '{column}' has no numeric values.")
    return to_native(
        {
            "column": column,
            "count": int(s.count()),
            "sum": float(s.sum()),
            "mean": float(s.mean()),
            "median": float(s.median()),
            "min": float(s.min()),
            "max": float(s.max()),
            "std": float(s.std()),
            "variance": float(s.var()),
            "percentiles": {
                "p25": float(s.quantile(0.25)),
                "p50": float(s.quantile(0.50)),
                "p75": float(s.quantile(0.75)),
                "p90": float(s.quantile(0.90)),
                "p99": float(s.quantile(0.99)),
            },
            "distribution": _histogram(s),
        }
    )


def _histogram(s: pd.Series, bins: int = 20) -> list[dict]:
    counts, edges = np.histogram(s, bins=bins)
    return [
        {"bin": f"{edges[i]:.2f}–{edges[i + 1]:.2f}", "count": int(counts[i])}
        for i in range(len(counts))
    ]


def categorical_summary(df: pd.DataFrame, column: str, top_n: int = 15) -> dict:
    if column not in df.columns:
        raise ValidationError(f"Column '{column}' not found.")
    vc = df[column].astype(str).value_counts()
    return to_native(
        {
            "column": column,
            "unique_count": int(df[column].nunique(dropna=True)),
            "top_values": [
                {"value": str(k), "count": int(v)}
                for k, v in vc.head(top_n).items()
            ],
            "other_count": int(vc.iloc[top_n:].sum()) if len(vc) > top_n else 0,
        }
    )


def timeseries(
    df: pd.DataFrame,
    date_column: str,
    metric: str | None = None,
    freq: str = "M",
    agg: str = "sum",
    top_n: int | None = None,
) -> dict:
    if date_column not in df.columns:
        raise ValidationError(f"Date column '{date_column}' not found.")
    work = df.copy()
    work[date_column] = pd.to_datetime(work[date_column], errors="coerce")
    work = work.dropna(subset=[date_column])
    work["__period"] = work[date_column].dt.to_period(freq).astype(str)

    if metric and metric in work.columns:
        grouped = work.groupby("__period")[metric].agg(agg)
    else:
        grouped = work.groupby("__period").size()

    result = [{"period": str(p), "value": to_native(v)} for p, v in grouped.items()]
    result.sort(key=lambda r: r["period"])

    growth = None
    if len(result) >= 2 and result[-2]["value"]:
        prev, cur = result[-2]["value"], result[-1]["value"]
        growth = round((cur - prev) / abs(prev) * 100, 2) if prev else None

    return {
        "date_column": date_column,
        "metric": metric,
        "frequency": freq,
        "aggregation": agg,
        "series": result,
        "period_over_period_growth_pct": growth,
    }


def group_aggregate(
    df: pd.DataFrame, by: str, metric: str | None, agg: str = "sum", top_n: int = 20
) -> dict:
    if by not in df.columns:
        raise ValidationError(f"Group column '{by}' not found.")
    if metric and metric in df.columns:
        metric = metric if pd.api.types.is_numeric_dtype(df[metric]) else metric
        grouped = df.groupby(by)[metric].agg(agg)
    else:
        grouped = df.groupby(by).size()
    grouped = grouped.sort_values(ascending=False).head(top_n)
    return to_native(
        {
            "group_by": by,
            "metric": metric,
            "aggregation": agg,
            "rows": [
                {"group": str(k), "value": to_native(v)} for k, v in grouped.items()
            ],
        }
    )


def correlation_matrix(df: pd.DataFrame, max_cols: int = 20) -> dict:
    cols = numeric_columns(df)[:max_cols]
    if len(cols) < 2:
        return {"columns": [], "matrix": []}
    corr = df[cols].corr(numeric_only=True).round(4).fillna(0)
    return {"columns": cols, "matrix": corr.values.tolist()}


def strong_correlations(df: pd.DataFrame, threshold: float = 0.5, max_cols: int = 20) -> list[dict]:
    cols = numeric_columns(df)[:max_cols]
    if len(cols) < 2:
        return []
    corr = df[cols].corr(numeric_only=True)
    out: list[dict] = []
    for i, a in enumerate(cols):
        for b in cols[i + 1 :]:
            v = corr.loc[a, b]
            if pd.notna(v) and abs(v) >= threshold:
                out.append({"column_a": a, "column_b": b, "correlation": round(float(v), 4)})
    out.sort(key=lambda x: abs(x["correlation"]), reverse=True)
    return out[:15]


# --------------------------------------------------------------------------- #
# KPI generation
# --------------------------------------------------------------------------- #
def generate_kpis(df: pd.DataFrame, roles: dict | None = None) -> list[dict]:
    roles = roles or infer_roles(df)
    kpis: list[dict] = []

    def add(key, label, value, unit, definition, category="general"):
        if value is None:
            return
        kpis.append(
            {
                "key": key,
                "label": label,
                "value": to_native(value),
                "unit": unit,
                "definition": definition,
                "category": category,
            }
        )

    revenue_col = _first(roles.get("revenue") or [])
    profit_col = _first(roles.get("profit") or [])
    quantity_col = _first(roles.get("quantity") or [])
    order_col = roles.get("order_id")
    customer_col = roles.get("customer_id")

    # record counts
    add("record_count", "Total Records", len(df), "rows",
        "Number of rows in the dataset (record grain).", "overview")
    if order_col:
        add("total_orders", "Total Orders", df[order_col].nunique(), "orders",
            f"Distinct values in '{order_col}'.", "sales")
    if customer_col:
        add("total_customers", "Total Customers", df[customer_col].nunique(), "customers",
            f"Distinct values in '{customer_col}'.", "customer")

    if revenue_col:
        total_rev = float(pd.to_numeric(df[revenue_col], errors="coerce").sum())
        add("total_revenue", f"Total {revenue_col.replace('_', ' ').title()}",
            total_rev, "currency",
            f"Sum of '{revenue_col}' across all rows.", "sales")
        if order_col and df[order_col].nunique():
            add("avg_order_value", "Average Order Value",
                total_rev / df[order_col].nunique(), "currency",
                f"Total '{revenue_col}' divided by distinct '{order_col}'.", "sales")
        if customer_col and df[customer_col].nunique():
            add("revenue_per_customer", "Revenue per Customer",
                total_rev / df[customer_col].nunique(), "currency",
                f"Total '{revenue_col}' divided by distinct '{customer_col}'.", "customer")

    if profit_col:
        total_profit = float(pd.to_numeric(df[profit_col], errors="coerce").sum())
        add("total_profit", f"Total {profit_col.replace('_', ' ').title()}",
            total_profit, "currency",
            f"Sum of '{profit_col}' across all rows.", "profitability")
        if revenue_col:
            total_rev = float(pd.to_numeric(df[revenue_col], errors="coerce").sum())
            if total_rev:
                add("profit_margin", "Profit Margin", round(total_profit / total_rev * 100, 2),
                    "%", f"'{profit_col}' sum ÷ '{revenue_col}' sum × 100.", "profitability")

    if quantity_col:
        add("total_units", "Total Units",
            float(pd.to_numeric(df[quantity_col], errors="coerce").sum()), "units",
            f"Sum of '{quantity_col}'.", "sales")

    discount_col = _first(roles.get("discount") or [])
    if discount_col:
        add("total_discount", "Total Discount",
            float(pd.to_numeric(df[discount_col], errors="coerce").sum()), "currency",
            f"Sum of '{discount_col}'.", "sales")

    late_col = roles.get("late")
    if late_col:
        series = pd.to_numeric(df[late_col], errors="coerce")
        rate = float(series.mean() * 100) if series.dropna().between(0, 1).all() else None
        if rate is not None:
            add("late_rate", "Late / Flag Rate", round(rate, 2), "%",
                f"Mean of '{late_col}' × 100 (expects a 0/1 flag).", "operations")

    return kpis


# --------------------------------------------------------------------------- #
# Insights
# --------------------------------------------------------------------------- #
def generate_insights(df: pd.DataFrame, roles: dict | None = None) -> list[dict]:
    roles = roles or infer_roles(df)
    insights: list[dict] = []

    revenue_col = _first(roles.get("revenue") or [])
    group_col = _first(roles.get("group_candidates") or [])
    date_col = roles.get("primary_date")

    if revenue_col and group_col:
        top = group_aggregate(df, group_col, revenue_col, "sum", top_n=1)
        if top["rows"]:
            row = top["rows"][0]
            insights.append(
                {
                    "type": "top_performer",
                    "title": f"Top {group_col}",
                    "detail": f"'{row['group']}' leads {group_col} by {revenue_col} "
                    f"({round(row['value'], 2)}).",
                }
            )

    if revenue_col and date_col:
        ts = timeseries(df, date_col, revenue_col, "M", "sum")
        g = ts.get("period_over_period_growth_pct")
        if g is not None:
            direction = "grown" if g >= 0 else "declined"
            insights.append(
                {
                    "type": "trend",
                    "title": "Recent trend",
                    "detail": f"{revenue_col} has {direction} {abs(g)}% in the latest period "
                    f"vs the previous one.",
                }
            )

    for corr in strong_correlations(df, threshold=0.6)[:3]:
        insights.append(
            {
                "type": "correlation",
                "title": "Strong relationship",
                "detail": f"'{corr['column_a']}' and '{corr['column_b']}' are correlated "
                f"(r={corr['correlation']}).",
            }
        )

    missing = df.isna().sum()
    missing = missing[missing > 0].sort_values(ascending=False)
    if len(missing):
        col = missing.index[0]
        pct = round(missing.iloc[0] / max(len(df), 1) * 100, 2)
        insights.append(
            {
                "type": "data_quality",
                "title": "Missing data",
                "detail": f"'{col}' has the most missing values ({pct}%).",
            }
        )

    return insights


def full_analytics(df: pd.DataFrame) -> dict:
    """One-shot bundle used by the analytics dashboard endpoint."""
    roles = infer_roles(df)
    numeric = (roles.get("numeric") or [])[:8]
    cats = (roles.get("group_candidates") or [])[:6]
    return to_native(
        {
            "roles": roles,
            "kpis": generate_kpis(df, roles),
            "insights": generate_insights(df, roles),
            "numeric": {c: numeric_summary(df, c) for c in numeric},
            "categorical": {c: categorical_summary(df, c) for c in cats},
            "time_series": (
                timeseries(df, roles["primary_date"], _first(roles.get("revenue") or []), "M", "sum")
                if roles.get("primary_date")
                else None
            ),
            "correlation": correlation_matrix(df),
        }
    )
