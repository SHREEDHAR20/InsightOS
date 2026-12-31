"""Data cleaning engine tests (API level) with before/after verification."""
from __future__ import annotations

from tests.conftest import upload_sample


def test_cleaning_preview_does_not_persist(client, auth_headers, sample_csv_bytes):
    ds_id = upload_sample(client, auth_headers, sample_csv_bytes)
    preview = client.post(
        f"/api/datasets/{ds_id}/clean",
        headers=auth_headers,
        json={"apply": False,
              "operations": [{"type": "fill_missing",
                              "params": {"column": "sales", "strategy": "mean"}}]},
    ).json()
    assert preview["diff"]["missing_removed"] == 1
    # dataset untouched
    profile = client.get(f"/api/datasets/{ds_id}/profile", headers=auth_headers).json()
    assert profile["overview"]["total_missing"] == 1


def test_cleaning_apply_persists(client, auth_headers, sample_csv_bytes):
    ds_id = upload_sample(client, auth_headers, sample_csv_bytes)
    result = client.post(
        f"/api/datasets/{ds_id}/clean",
        headers=auth_headers,
        json={"apply": True,
              "operations": [
                  {"type": "fill_missing",
                   "params": {"column": "sales", "strategy": "mean"}},
                  {"type": "drop_columns", "params": {"columns": ["profit"]}},
              ]},
    ).json()
    assert result["applied"] is True
    assert result["after"]["column_count"] == 7
    assert result["after"]["missing_values"] == 0

    history = client.get(f"/api/datasets/{ds_id}/cleaning-history", headers=auth_headers).json()
    assert len(history) == 2
    assert {h["operation_type"] for h in history} == {"fill_missing", "drop_columns"}


def test_standardize_columns(client, auth_headers):
    import pandas as pd

    df = pd.DataFrame({"Order ID": [1, 2], "Total Sales": [10, 20]})
    resp = client.post(
        "/api/datasets/upload",
        headers=auth_headers,
        files={"file": ("weird.csv", df.to_csv(index=False).encode(), "text/csv")},
    )
    ds_id = resp.json()["id"]
    out = client.post(
        f"/api/datasets/{ds_id}/clean",
        headers=auth_headers,
        json={"apply": True, "operations": [{"type": "standardize_columns", "params": {}}]},
    ).json()
    assert out["after"]["columns"] == ["order_id", "total_sales"]


def test_drop_duplicates(client, auth_headers):
    import pandas as pd

    df = pd.DataFrame({"a": [1, 1, 2, 2, 3], "b": [1, 1, 2, 2, 3]})
    ds_id = client.post(
        "/api/datasets/upload", headers=auth_headers,
        files={"file": ("dup.csv", df.to_csv(index=False).encode(), "text/csv")},
    ).json()["id"]
    out = client.post(
        f"/api/datasets/{ds_id}/clean", headers=auth_headers,
        json={"apply": True,
              "operations": [{"type": "drop_duplicates", "params": {}}]},
    ).json()
    assert out["diff"]["duplicates_removed"] == 2
    assert out["after"]["row_count"] == 3
