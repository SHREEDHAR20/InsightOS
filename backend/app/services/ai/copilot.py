"""AI Business Intelligence Copilot.

Pipeline:
  1. Build a *safe* dataset context (schema + roles + KPI definitions, no PII rows).
  2. Ask the LLM to translate the question into a structured plan, OR use the
     deterministic rule-based planner when no LLM is configured.
  3. Execute the plan through the controlled query engine (never arbitrary code).
  4. Narrate the verified result (LLM if available, template otherwise).

Hard security rules: the LLM never receives raw data rows, never emits code,
and every column/operation in a plan is validated against the real schema.
"""
from __future__ import annotations

from typing import Any

from app.core.logging_conf import get_logger
from app.core.errors import ValidationError
from app.services import analytics, query_engine
from app.services.ai.llm_client import llm_client
from app.utils.dataframe import to_native

logger = get_logger(__name__)

PII_HINTS = ("email", "password", "phone", "street", "address", "ssn", "fname",
             "lname", "first_name", "last_name", "name")

SYSTEM_PLANNER = (
    "You are the planning engine of a business-intelligence assistant. "
    "Given a dataset schema and a user question, output ONLY a JSON object of the "
    "form {\"operation\": <op>, \"params\": {...}}. "
    "Allowed operations and parameters are provided. Never invent columns. "
    "Never output code or SQL. If the question cannot be answered from the schema, "
    "return {\"operation\": \"summary\", \"params\": {}}."
)

SYSTEM_NARRATOR = (
    "You are a senior data analyst. Explain the verified computation result in plain "
    "business language in 2-5 sentences. Use ONLY the numbers provided — never invent "
    "figures. If data is insufficient, say so explicitly."
)


def _is_pii(name: str) -> bool:
    low = name.lower()
    return any(h in low for h in PII_HINTS)


def build_context(df) -> dict:
    """Dataset context safe to send to an LLM (no rows, no PII columns)."""
    roles = analytics.infer_roles(df)
    columns = []
    for c in df.columns:
        if _is_pii(str(c)):
            continue
        kind = roles and "numeric" if c in (roles.get("numeric") or []) else "categorical"
        columns.append({"name": str(c), "kind": kind})
    kpi_defs = [{"key": k["key"], "definition": k["definition"]}
                for k in analytics.generate_kpis(df, roles)]
    return {
        "row_count": int(len(df)),
        "column_count": int(df.shape[1]),
        "columns": columns,
        "revenue_like": roles.get("revenue"),
        "profit_like": roles.get("profit"),
        "date_column": roles.get("primary_date"),
        "group_candidates": roles.get("group_candidates"),
        "kpi_definitions": kpi_defs,
        "available_operations": query_engine.plan_schema_hint(),
    }


# --------------------------------------------------------------------------- #
# Rule-based planner (deterministic fallback)
# --------------------------------------------------------------------------- #
def rule_based_plan(question: str, roles: dict) -> dict:
    q = question.lower()
    date_col = roles.get("primary_date")
    revenue = (roles.get("revenue") or [None])[0]
    group = (roles.get("group_candidates") or [None])[0]
    numeric = roles.get("numeric") or []

    freq = "M"
    if "day" in q or "daily" in q:
        freq = "D"
    elif "week" in q:
        freq = "W"
    elif "quarter" in q:
        freq = "Q"
    elif "year" in q or "annual" in q:
        freq = "Y"

    if any(k in q for k in ("trend", "over time", "monthly", "growth", "seasonal", "evolution")) and date_col:
        return {"operation": "timeseries",
                "params": {"date_column": date_col, "metric": revenue, "freq": freq, "agg": "sum"}}
    if any(k in q for k in ("correlation", "relationship", "related", "associated", "connected")):
        return {"operation": "correlation", "params": {}}
    if any(k in q for k in ("missing", "null", "quality", "duplicate", "clean")):
        return {"operation": "summary", "params": {}}
    if any(k in q for k in ("kpi", "overview", "summary", "findings", "insight",
                            "important", "recommend", "performance")):
        return {"operation": "kpis", "params": {}}
    if any(k in q for k in ("top", "highest", "best", "most", "which", "leading", "rank", "biggest")) and group:
        return {"operation": "top_n",
                "params": {"group_by": group, "metric": revenue, "agg": "sum", "n": 10}}
    if any(k in q for k in ("compare", "versus", " vs ", "breakdown", "by ")) and group:
        return {"operation": "aggregate",
                "params": {"group_by": group, "metric": revenue, "agg": "sum", "top_n": 15}}
    if numeric:
        return {"operation": "describe", "params": {"column": revenue or numeric[0]}}
    return {"operation": "summary", "params": {}}


def plan_question(question: str, context: dict, roles: dict) -> tuple[dict, bool, str]:
    """Return (plan, used_llm, reasoning)."""
    if llm_client.enabled:
        messages = [
            {"role": "system", "content": SYSTEM_PLANNER},
            {"role": "user", "content": f"SCHEMA:\n{context}\n\nQUESTION: {question}"},
        ]
        plan = llm_client.chat_json(messages)
        if plan and plan.get("operation") in query_engine.SUPPORTED_OPERATIONS:
            return plan, True, "Planned by LLM."
        logger.info("LLM plan unusable; using rule-based planner")
    return rule_based_plan(question, roles), False, "Planned by deterministic rules (no LLM)."


def _chart_from_plan(plan: dict, result: dict) -> dict | None:
    op = plan.get("operation")
    if op in ("top_n", "aggregate") and result.get("rows"):
        return {"chart_type": "bar", "title": f"{result.get('metric') or 'count'} by "
                f"{result.get('group_by')}", "x_label": result.get("group_by"),
                "y_label": result.get("metric") or "count",
                "data": [{"name": r["group"], "value": r["value"]} for r in result["rows"]]}
    if op == "timeseries" and result.get("series"):
        return {"chart_type": "line", "title": f"{result.get('metric') or 'records'} over time",
                "x_label": result.get("date_column"),
                "y_label": result.get("metric") or "count",
                "data": [{"name": s["period"], "value": s["value"]} for s in result["series"]]}
    return None


def _template_explanation(question: str, plan: dict, result: dict) -> str:
    op = plan.get("operation")
    if op == "kpis":
        kpis = result.get("kpis", [])
        highlight = "; ".join(f"{k['label']}: {k['value']}" for k in kpis[:5])
        return f"Here are the key metrics for this dataset — {highlight}."
    if op in ("top_n", "aggregate") and result.get("rows"):
        top = result["rows"][0]
        metric = result.get("metric") or "records"
        return (f"Grouped by {result.get('group_by')}, the largest contributor is "
                f"'{top['group']}' with {top['value']} ({metric}).")
    if op == "timeseries" and result.get("series"):
        g = result.get("period_over_period_growth_pct")
        tail = f" Latest period-over-period change: {g}%." if g is not None else ""
        return (f"The series spans {len(result['series'])} periods.{tail} "
                f"Latest value: {result['series'][-1]['value']}.")
    if op == "correlation" and result.get("columns"):
        return f"Computed a correlation matrix across {len(result['columns'])} numeric columns."
    if op == "summary":
        return (f"The dataset has {result.get('row_count')} rows and "
                f"{result.get('column_count')} columns.")
    return "I computed the requested analysis from the dataset."


def explain(question: str, plan: dict, result: dict) -> tuple[str, bool]:
    if llm_client.enabled:
        messages = [
            {"role": "system", "content": SYSTEM_NARRATOR},
            {"role": "user", "content": f"QUESTION: {question}\nPLAN: {plan}\nRESULT: {result}"},
        ]
        text = llm_client.chat(messages)
        if text:
            return text.strip(), True
    return _template_explanation(question, plan, result), False


def answer(df, question: str) -> dict:
    roles = analytics.infer_roles(df)
    context = build_context(df)
    plan, plan_llm, reasoning = plan_question(question, context, roles)
    try:
        result = query_engine.execute_plan(df, plan)
    except ValidationError as exc:
        result = {"error": str(exc)}
    if "error" in result:
        return {
            "answer": f"I couldn't compute that from the available data: {result['error']}",
            "plan": plan,
            "result": result,
            "chart": None,
            "used_llm": plan_llm,
            "reasoning": reasoning,
        }
    text, narr_llm = explain(question, plan, result)
    return to_native({
        "answer": text,
        "plan": plan,
        "result": result,
        "chart": _chart_from_plan(plan, result),
        "used_llm": plan_llm or narr_llm,
        "reasoning": reasoning,
    })


def suggested_questions(df) -> list[str]:
    roles = analytics.infer_roles(df)
    suggestions = ["What are the most important findings in this dataset?"]
    revenue = (roles.get("revenue") or [None])[0]
    group = (roles.get("group_candidates") or [None])[0]
    date_col = roles.get("primary_date")
    if revenue and group:
        suggestions.append(f"Which {group} generates the highest {revenue}?")
    if date_col and revenue:
        suggestions.append(f"What is the monthly trend of {revenue}?")
    if group:
        suggestions.append(f"Give a breakdown by {group}.")
    suggestions.append("Identify unusual patterns in the data.")
    suggestions.append("Summarise the data quality.")
    return suggestions[:6]
