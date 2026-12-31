"""Authentication and user-isolation tests."""
from __future__ import annotations


def test_register_login_me(client):
    import uuid

    email = f"a_{uuid.uuid4().hex[:8]}@example.com"
    reg = client.post("/api/auth/register", json={"email": email, "password": "password123"})
    assert reg.status_code == 201
    token = reg.json()["access_token"]

    login = client.post("/api/auth/login", json={"email": email, "password": "password123"})
    assert login.status_code == 200
    assert login.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == email


def test_login_wrong_password(client, auth_headers):
    # fetch the email of the auth_headers user via /me
    me = client.get("/api/auth/me", headers=auth_headers).json()
    bad = client.post("/api/auth/login", json={"email": me["email"], "password": "wrongpass"})
    assert bad.status_code == 401


def test_protected_route_requires_token(client):
    assert client.get("/api/datasets").status_code == 401


def test_duplicate_registration_rejected(client, auth_headers):
    me = client.get("/api/auth/me", headers=auth_headers).json()
    dup = client.post("/api/auth/register", json={"email": me["email"], "password": "password123"})
    assert dup.status_code == 422


def test_user_isolation(client, auth_headers, sample_csv_bytes):
    from tests.conftest import upload_sample

    ds_id = upload_sample(client, auth_headers, sample_csv_bytes)

    # a second user must not see or access the first user's dataset
    import uuid

    email = f"other_{uuid.uuid4().hex[:8]}@example.com"
    other = client.post("/api/auth/register", json={"email": email, "password": "password123"})
    other_headers = {"Authorization": f"Bearer {other.json()['access_token']}"}

    assert client.get("/api/datasets", headers=other_headers).json() == []
    forbidden = client.get(f"/api/datasets/{ds_id}", headers=other_headers)
    assert forbidden.status_code == 403
