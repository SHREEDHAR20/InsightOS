"""Dataset upload, preview and profiling tests."""
from __future__ import annotations

from tests.conftest import upload_sample


def test_upload_and_metadata(client, auth_headers, sample_csv_bytes):
    ds_id = upload_sample(client, auth_headers, sample_csv_bytes)
    detail = client.get(f"/api/datasets/{ds_id}", headers=auth_headers).json()
    assert detail["row_count"] == 8
    assert detail["column_count"] == 8
    assert detail["file_type"] == "csv"


def test_preview_pagination(client, auth_headers, sample_csv_bytes):
    ds_id = upload_sample(client, auth_headers, sample_csv_bytes)
    prev = client.get(f"/api/datasets/{ds_id}/preview?page=1&page_size=3",
                      headers=auth_headers).json()
    assert prev["total_rows"] == 8
    assert prev["total_pages"] == 3
    assert len(prev["rows"]) == 3


def test_profile_report(client, auth_headers, sample_csv_bytes):
    ds_id = upload_sample(client, auth_headers, sample_csv_bytes)
    profile = client.get(f"/api/datasets/{ds_id}/profile", headers=auth_headers).json()
    assert profile["overview"]["row_count"] == 8
    assert profile["overview"]["column_count"] == 8
    # sales has one missing value
    sales_col = next(c for c in profile["columns"] if c["name"] == "sales")
    assert sales_col["missing_count"] == 1
    assert profile["overview"]["memory_bytes"] > 0
    assert "quality_score" in profile
    # order_id should be flagged as identifier
    assert "order_id" in profile["identifier_columns"]


def test_quality_endpoint(client, auth_headers, sample_csv_bytes):
    ds_id = upload_sample(client, auth_headers, sample_csv_bytes)
    quality = client.get(f"/api/datasets/{ds_id}/quality", headers=auth_headers).json()
    assert 0 <= quality["quality_score"] <= 100
    assert any(m["column"] == "sales" for m in quality["missing_by_column"])


def test_reject_unsupported_file(client, auth_headers):
    resp = client.post(
        "/api/datasets/upload",
        headers=auth_headers,
        files={"file": ("bad.txt", b"hello", "text/plain")},
    )
    assert resp.status_code == 422


def test_rename_and_delete(client, auth_headers, sample_csv_bytes):
    ds_id = upload_sample(client, auth_headers, sample_csv_bytes)
    renamed = client.patch(f"/api/datasets/{ds_id}", headers=auth_headers,
                           json={"name": "Renamed"}).json()
    assert renamed["name"] == "Renamed"
    assert client.delete(f"/api/datasets/{ds_id}", headers=auth_headers).status_code == 204
    assert client.get(f"/api/datasets/{ds_id}", headers=auth_headers).status_code == 404
