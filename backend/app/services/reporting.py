"""Report generation: PDF, Excel and CSV exports.

Reports bundle the dataset overview, data-quality summary, KPIs, trends,
insights and recommendations.  All numbers come from the deterministic engines.
"""
from __future__ import annotations

import io
from datetime import datetime, timezone

import pandas as pd

from app.services import analytics, profiling
from app.utils.dataframe import to_native


def build_report_data(df: pd.DataFrame, title: str = "Dataset Report") -> dict:
    profile = profiling.profile_dataframe(df)
    roles = analytics.infer_roles(df)
    kpis = analytics.generate_kpis(df, roles)
    insights = analytics.generate_insights(df, roles)
    recommendations = _recommendations(profile, kpis, insights)
    return to_native(
        {
            "title": title,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "overview": profile["overview"],
            "quality_score": profile["quality_score"],
            "quality_issues": profile["quality_issues"],
            "missing_by_column": profile["missing_by_column"][:10],
            "kpis": kpis,
            "insights": insights,
            "recommendations": recommendations,
            "columns": [
                {"name": c["name"], "type": c["dtype"], "missing_pct": c["missing_pct"],
                 "unique_count": c["unique_count"]}
                for c in profile["columns"]
            ],
        }
    )


def _recommendations(profile: dict, kpis: list[dict], insights: list[dict]) -> list[str]:
    recs: list[str] = []
    if profile["overview"]["duplicate_rows"]:
        recs.append("Remove duplicate rows to avoid double-counting in aggregates.")
    high_missing = [m for m in profile["missing_by_column"] if m["missing_pct"] >= 30]
    if high_missing:
        cols = ", ".join(m["column"] for m in high_missing[:3])
        recs.append(f"Address heavy missingness in: {cols} (impute or drop).")
    if profile["outliers"]:
        top = profile["outliers"][0]
        recs.append(
            f"Investigate outliers in '{top['column']}' "
            f"({top['outlier_count']} values outside IQR bounds)."
        )
    if profile["identifier_columns"]:
        recs.append("Exclude identifier columns from aggregation to avoid meaningless sums.")
    for k in kpis:
        if k["key"] == "profit_margin" and isinstance(k["value"], (int, float)) and k["value"] < 15:
            recs.append("Profit margin is modest — review pricing and discount strategy.")
        if k["key"] == "late_rate" and isinstance(k["value"], (int, float)) and k["value"] > 20:
            recs.append("High late/flag rate — review operational process bottlenecks.")
    if not recs:
        recs.append("Data quality looks healthy; proceed to deeper segmentation and forecasting.")
    return recs[:6]


# --------------------------------------------------------------------------- #
# CSV / Excel
# --------------------------------------------------------------------------- #
def to_csv(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def to_excel(df: pd.DataFrame, report: dict) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        pd.DataFrame([report["overview"]]).T.rename(columns={0: "value"}).to_excel(
            writer, sheet_name="Overview"
        )
        if report["kpis"]:
            pd.DataFrame(report["kpis"]).to_excel(writer, sheet_name="KPIs", index=False)
        if report["insights"]:
            pd.DataFrame(report["insights"]).to_excel(writer, sheet_name="Insights", index=False)
        if report["missing_by_column"]:
            pd.DataFrame(report["missing_by_column"]).to_excel(
                writer, sheet_name="Quality", index=False
            )
        pd.DataFrame(report["recommendations"], columns=["recommendation"]).to_excel(
            writer, sheet_name="Recommendations", index=False
        )
        df.head(5000).to_excel(writer, sheet_name="Data", index=False)
    return buf.getvalue()


# --------------------------------------------------------------------------- #
# PDF
# --------------------------------------------------------------------------- #
def to_pdf(report: dict) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        ListFlowable,
        ListItem,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    styles = getSampleStyleSheet()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=report["title"])
    elements: list = []

    elements.append(Paragraph(report["title"], styles["Title"]))
    elements.append(
        Paragraph(f"Generated: {report['generated_at']}", styles["Normal"])
    )
    elements.append(Spacer(1, 0.4 * cm))

    ov = report["overview"]
    elements.append(Paragraph("1. Dataset Overview", styles["Heading2"]))
    overview_rows = [["Metric", "Value"]] + [
        [k.replace("_", " ").title(), str(ov[k])] for k in ov
    ]
    elements.append(_table(overview_rows, Table, TableStyle, colors, styles))
    elements.append(
        Paragraph(f"Data quality score: <b>{report['quality_score']}/100</b>", styles["Normal"])
    )
    elements.append(Spacer(1, 0.4 * cm))

    elements.append(Paragraph("2. Key Performance Indicators", styles["Heading2"]))
    if report["kpis"]:
        kpi_rows = [["KPI", "Value", "Definition"]]
        for k in report["kpis"]:
            unit = f" {k['unit']}" if k.get("unit") else ""
            kpi_rows.append([k["label"], f"{k['value']}{unit}", k["definition"]])
        elements.append(_table(kpi_rows, Table, TableStyle, colors, styles))
    else:
        elements.append(Paragraph("No KPIs could be derived.", styles["Normal"]))
    elements.append(Spacer(1, 0.4 * cm))

    elements.append(Paragraph("3. Key Insights", styles["Heading2"]))
    if report["insights"]:
        elements.append(
            ListFlowable(
                [ListItem(Paragraph(f"<b>{i['title']}:</b> {i['detail']}", styles["Normal"]))
                 for i in report["insights"]],
                bulletType="bullet",
            )
        )
    else:
        elements.append(Paragraph("No notable insights detected.", styles["Normal"]))
    elements.append(Spacer(1, 0.4 * cm))

    elements.append(Paragraph("4. Data Quality Issues", styles["Heading2"]))
    if report["quality_issues"]:
        elements.append(
            ListFlowable(
                [ListItem(Paragraph(f"[{i['severity']}] {i['message']}", styles["Normal"]))
                 for i in report["quality_issues"]],
                bulletType="bullet",
            )
        )
    else:
        elements.append(Paragraph("No data-quality issues detected.", styles["Normal"]))
    elements.append(Spacer(1, 0.4 * cm))

    elements.append(Paragraph("5. Recommendations", styles["Heading2"]))
    elements.append(
        ListFlowable(
            [ListItem(Paragraph(r, styles["Normal"])) for r in report["recommendations"]],
            bulletType="bullet",
        )
    )

    doc.build(elements)
    return buf.getvalue()


def _table(rows, Table, TableStyle, colors, styles):
    table = Table(rows, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
            ]
        )
    )
    return table
