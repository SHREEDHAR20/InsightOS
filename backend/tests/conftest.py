"""Shared pytest fixtures.

Environment variables are set *before* importing the app so the cached Settings
singleton and the SQLAlchemy engine point at temporary paths.
"""
from __future__ import annotations

import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="insightos_test_")
os.environ.setdefault("INSIGHTOS_DATABASE_URL", f"sqlite:///{_TMP}/test.db")
os.environ.setdefault("INSIGHTOS_STORAGE_DIR", f"{_TMP}/storage")
os.environ.setdefault("INSIGHTOS_SECRET_KEY", "test-secret-key")
os.environ["OPENAI_API_KEY"] = ""  # force deterministic fallback in tests

import pandas as pd  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def auth_headers(client):
    """Register a fresh user and return bearer headers."""
    import uuid

    email = f"user_{uuid.uuid4().hex[:8]}@example.com"
    resp = client.post("/api/auth/register", json={"email": email, "password": "password123",
                                                   "full_name": "Test User"})
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def sample_csv_bytes() -> bytes:
    df = pd.DataFrame(
        {
            "order_id": [1, 2, 3, 4, 5, 6, 7, 8],
            "region": ["North", "South", "North", "East", "South", "North", "East", "West"],
            "product": ["A", "B", "A", "C", "B", "C", "A", "B"],
            "sales": [100.0, 200.0, 150.0, 300.0, 250.0, 400.0, None, 120.0],
            "quantity": [1, 2, 3, 1, 2, 4, 1, 2],
            "profit": [10.0, -5.0, 20.0, 30.0, 25.0, 40.0, 15.0, 12.0],
            "order_date": ["2023-01-01", "2023-01-15", "2023-02-01", "2023-02-20",
                           "2023-03-05", "2023-03-25", "2023-04-10", "2023-04-28"],
            "customer_id": [101, 102, 103, 101, 102, 104, 103, 105],
        }
    )
    return df.to_csv(index=False).encode("utf-8")


def upload_sample(client, headers, sample_csv_bytes) -> str:
    resp = client.post(
        "/api/datasets/upload",
        headers=headers,
        files={"file": ("sample.csv", sample_csv_bytes, "text/csv")},
        data={"name": "Sample Dataset"},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]
