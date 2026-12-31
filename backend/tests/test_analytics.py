"""Analytics & KPI calculation tests verified against known values."""
from __future__ import annotations

from tests.conftest import upload_sample


def test_kpis_math(client, auth_headers, sample_csv_bytes):
    ds_id = upload_sample(client, auth_headers, sample_csv_bytes)
    data = client.get(f"/api/datasets/{ds_id}/analytics", headers=auth_headers).json()
    kpis = {k["key"]: k["value"] for k in data["kpis"]}

    # sales = 100+200+150+300+250+400+120 (NaN skipped) = 1520
    assert kpis["total_revenue"] == 1520.0
    assert kpis["total_orders"] == 8
    assert kpis["total_customers"] == 5
    assert kpis["total_units"] == 16
    assert kpis["total_profit"] == 147.0
    assert kpis["avg_order_value"] == 190.0
    assert round(kpis["profit_margin"], 2) == 9.67
    # every KPI documents its definition
    assert all(k["definition"] for k in data["kpis"])


def test_aggregate_by_region(client, auth_headers, sample_csv_bytes):
    ds_id = upload_sample(client, auth_headers, sample_csv_bytes)
    res = client.post(
        f"/api/datasets/{ds_id}/analytics/aggregate",
        headers=auth_headers,
        json={"group_by": "region", "metric": "sales", "agg": "sum"},
    ).json()
    groups = {r["group"]: r["value"] for r in res["rows"]}
    assert groups["North"] == 650.0
    assert groups["South"] == 450.0
    assert groups["East"] == 300.0
    assert groups["West"] == 120.0


def test_timeseries(client, auth_headers, sample_csv_bytes):
    ds_id = upload_sample(client, auth_headers, sample_csv_bytes)
    res = client.post(
        f"/api/datasets/{ds_id}/analytics/timeseries",
        headers=auth_headers,
        json={"date_column": "order_date", "metric": "sales", "freq": "M", "agg": "sum"},
    ).json()
    assert len(res["series"]) == 4  # Jan..Apr


def test_correlation(client, auth_headers, sample_csv_bytes):
    ds_id = upload_sample(client, auth_headers, sample_csv_bytes)
    res = client.get(f"/api/datasets/{ds_id}/analytics/correlation", headers=auth_headers).json()
    assert "sales" in res["columns"]
    assert len(res["matrix"]) == len(res["columns"])


def test_chart_suggestions_and_build(client, auth_headers, sample_csv_bytes):
    ds_id = upload_sample(client, auth_headers, sample_csv_bytes)
    suggestions = client.get(f"/api/datasets/{ds_id}/charts/suggest",
                             headers=auth_headers).json()["suggestions"]
    assert suggestions, "expected at least one chart suggestion"

    chart = client.post(
        f"/api/datasets/{ds_id}/charts/build",
        headers=auth_headers,
        json={"chart_type": "bar", "x": "region", "y": "sales", "aggregation": "sum"},
    ).json()
    assert chart["chart_type"] == "bar"
    assert chart["data"][0]["name"] == "North"


def test_ml_insights_handles_small_data(client, auth_headers, sample_csv_bytes):
    ds_id = upload_sample(client, auth_headers, sample_csv_bytes)
    res = client.get(f"/api/datasets/{ds_id}/insights", headers=auth_headers).json()
    # 8 rows < 30 -> anomaly detection gracefully reports unavailability
    assert res["anomalies"]["available"] is False
