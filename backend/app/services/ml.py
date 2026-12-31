"""Machine-learning & advanced insights.

Methods are applied only when the dataset supports them; every result reports
the method used, the data analysed, the interpretation and its limitations.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from app.core.errors import ValidationError
from app.services import analytics
from app.utils.dataframe import numeric_columns, to_native, try_parse_datetimes


def detect_anomalies(df: pd.DataFrame, columns: list[str] | None = None,
                     contamination: float = 0.05) -> dict:
    from sklearn.ensemble import IsolationForest
    from sklearn.preprocessing import StandardScaler

    num_cols = columns or numeric_columns(df)
    num_cols = [c for c in num_cols if c in df.columns]
    if len(num_cols) == 0:
        raise ValidationError("Anomaly detection requires at least one numeric column.")

    features = df[num_cols].apply(pd.to_numeric, errors="coerce").dropna()
    if len(features) < 30:
        raise ValidationError("Not enough rows for reliable anomaly detection (need >= 30).")
    if len(features) > 20000:
        features = features.sample(20000, random_state=42)

    scaled = StandardScaler().fit_transform(features)
    model = IsolationForest(contamination=contamination, random_state=42, n_estimators=150)
    preds = model.fit_predict(scaled)
    scores = -model.score_samples(scaled)  # higher = more anomalous

    mask = preds == -1
    n_anom = int(mask.sum())
    top_idx = np.argsort(scores)[::-1][:10]
    top_rows = []
    for i in top_idx:
        if not mask[i]:
            continue
        row = features.iloc[i].to_dict()
        top_rows.append({"row_index": int(features.index[i]), "score": to_native(scores[i]),
                         "values": to_native(row)})

    return to_native(
        {
            "method": "IsolationForest (scikit-learn)",
            "data_analyzed": {
                "features": num_cols,
                "rows": int(len(features)),
                "contamination": contamination,
            },
            "output": {
                "anomaly_count": n_anom,
                "anomaly_pct": round(n_anom / len(features) * 100, 2),
                "top_anomalies": top_rows,
            },
            "interpretation": f"{n_anom} records ({round(n_anom / len(features) * 100, 2)}%) "
            "behave differently from the majority across the selected features.",
            "limitations": "IsolationForest is unsupervised; 'anomaly' means unusual, not "
            "necessarily an error. Results depend on feature scaling and contamination.",
        }
    )


def segment(df: pd.DataFrame, feature_columns: list[str] | None = None,
            n_clusters: int = 4) -> dict:
    from sklearn.cluster import KMeans
    from sklearn.preprocessing import StandardScaler

    num_cols = feature_columns or numeric_columns(df)
    num_cols = [c for c in num_cols if c in df.columns]
    if len(num_cols) < 1:
        raise ValidationError("Segmentation requires at least one numeric column.")

    features = df[num_cols].apply(pd.to_numeric, errors="coerce").dropna()
    if len(features) < n_clusters * 5:
        raise ValidationError("Not enough rows to form meaningful segments.")
    if len(features) > 20000:
        features = features.sample(20000, random_state=42)
    n_clusters = max(2, min(n_clusters, len(features) // 5 or 2))

    scaled = StandardScaler().fit_transform(features)
    km = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = km.fit_predict(scaled)

    segments = []
    for c in range(n_clusters):
        subset = features[labels == c]
        segments.append(
            {
                "segment": int(c),
                "size": int(len(subset)),
                "share_pct": round(len(subset) / len(features) * 100, 2),
                "centroids": to_native(subset.mean().round(3).to_dict()),
            }
        )
    segments.sort(key=lambda s: s["size"], reverse=True)

    return to_native(
        {
            "method": f"KMeans clustering (k={n_clusters}, scikit-learn)",
            "data_analyzed": {"features": num_cols, "rows": int(len(features))},
            "output": {"n_clusters": n_clusters, "segments": segments},
            "interpretation": "Records are grouped into segments that share similar feature "
            "profiles. Larger segments with distinct centroids are the most actionable.",
            "limitations": "KMeans assumes roughly spherical clusters and a fixed k; "
            "standardisation affects the outcome.",
        }
    )


def trend_analysis(df: pd.DataFrame, date_column: str | None = None,
                   metric: str | None = None, freq: str = "M") -> dict:
    roles = analytics.infer_roles(df)
    date_column = date_column or roles.get("primary_date")
    metric = metric or (roles.get("revenue") or [None])[0]
    if not date_column:
        raise ValidationError("No date column available for trend analysis.")

    ts = analytics.timeseries(df, date_column, metric, freq, "sum")
    series = ts["series"]
    if len(series) < 3:
        raise ValidationError("Not enough periods for trend analysis.")

    xs = np.arange(len(series))
    ys = np.array([s["value"] for s in series], dtype=float)
    slope, intercept = np.polyfit(xs, ys, 1)
    fitted = slope * xs + intercept
    ss_res = float(((ys - fitted) ** 2).sum())
    ss_tot = float(((ys - ys.mean()) ** 2).sum()) or 1.0
    r2 = 1 - ss_res / ss_tot

    direction = "upward" if slope > 0 else "downward" if slope < 0 else "flat"
    return to_native(
        {
            "method": "Ordinary least squares linear trend on aggregated periods",
            "data_analyzed": {"date_column": date_column, "metric": metric, "freq": freq,
                              "periods": len(series)},
            "output": {
                "slope_per_period": float(slope),
                "r_squared": round(r2, 4),
                "direction": direction,
                "series": series,
                "forecast_next": float(slope * len(series) + intercept),
            },
            "interpretation": f"The metric has a {direction} linear trend (R²={round(r2, 3)}).",
            "limitations": "A linear fit ignores seasonality and non-linear dynamics; "
            "the forecast is a simple extrapolation of the fitted line.",
        }
    )


def advanced_insights(df: pd.DataFrame) -> dict:
    """Bundle: correlation insights + anomaly summary where applicable."""
    out: dict = {"correlations": analytics.strong_correlations(df)}
    try:
        out["anomalies"] = detect_anomalies(df)
    except ValidationError as exc:
        out["anomalies"] = {"available": False, "reason": str(exc)}
    return to_native(out)
