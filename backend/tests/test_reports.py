"""Report generation tests (PDF / Excel / CSV)."""
from __future__ import annotations

from tests.conftest import upload_sample


def _generate(client, headers, ds_id, report_type):
    return client.post(
        "/api/reports/generate",
        headers=headers,
        json={"dataset_id": ds_id, "report_type": report_type},
    )


def test_generate_all_formats(client, auth_headers, sample_csv_bytes):
    ds_id = upload_sample(client, auth_headers, sample_csv_bytes)

    pdf = _generate(client, auth_headers, ds_id, "pdf")
    assert pdf.status_code == 200
    assert pdf.json()["report_type"] == "pdf"

    excel = _generate(client, auth_headers, ds_id, "excel")
    assert excel.status_code == 200

    csv = _generate(client, auth_headers, ds_id, "csv")
    assert csv.status_code == 200

    reports = client.get("/api/reports", headers=auth_headers).json()
    assert len(reports) == 3


def test_download_report(client, auth_headers, sample_csv_bytes):
    ds_id = upload_sample(client, auth_headers, sample_csv_bytes)
    report = _generate(client, auth_headers, ds_id, "pdf").json()
    download = client.get(f"/api/reports/{report['id']}/download", headers=auth_headers)
    assert download.status_code == 200
    assert download.headers["content-type"] == "application/pdf"
    assert download.content[:4] == b"%PDF"


def test_history_endpoint(client, auth_headers, sample_csv_bytes):
    ds_id = upload_sample(client, auth_headers, sample_csv_bytes)
    _generate(client, auth_headers, ds_id, "csv")
    history = client.get("/api/history", headers=auth_headers).json()
    assert any(d["id"] == ds_id for d in history["datasets"])
    assert history["reports"]
