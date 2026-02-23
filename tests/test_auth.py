"""Tests for auth, rate limiting, and usage tracking (Phase 2)."""

import os
import tempfile

import pytest
from fastapi.testclient import TestClient


ADMIN_KEY = "test-admin-key"


def _admin_headers():
    return {"Authorization": f"Bearer {ADMIN_KEY}"}


# ---------------------------------------------------------------------------
# Admin key management
# ---------------------------------------------------------------------------

def test_create_api_key(client):
    resp = client.post(
        "/v1/admin/keys",
        json={"tier": "free", "description": "test key"},
        headers=_admin_headers(),
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "key_id" in data
    assert "raw_key" in data
    assert data["tier"] == "free"
    assert data["raw_key"].startswith("sk-sam-")


def test_list_api_keys(client):
    # Create a key first
    client.post(
        "/v1/admin/keys",
        json={"tier": "pro"},
        headers=_admin_headers(),
    )
    resp = client.get("/v1/admin/keys", headers=_admin_headers())
    assert resp.status_code == 200
    data = resp.json()
    assert "keys" in data
    assert len(data["keys"]) >= 1


def test_revoke_api_key(client):
    # Create then revoke
    create_resp = client.post(
        "/v1/admin/keys",
        json={"tier": "free"},
        headers=_admin_headers(),
    )
    key_id = create_resp.json()["key_id"]

    resp = client.delete(f"/v1/admin/keys/{key_id}", headers=_admin_headers())
    assert resp.status_code == 200
    assert resp.json()["status"] == "revoked"


def test_revoke_nonexistent_key(client):
    resp = client.delete("/v1/admin/keys/nonexistent", headers=_admin_headers())
    assert resp.status_code == 404


def test_admin_requires_auth(client):
    resp = client.get("/v1/admin/keys")
    assert resp.status_code == 403


def test_admin_wrong_key(client):
    resp = client.get(
        "/v1/admin/keys",
        headers={"Authorization": "Bearer wrong-key"},
    )
    assert resp.status_code == 403


# ---------------------------------------------------------------------------
# Usage stats
# ---------------------------------------------------------------------------

def test_usage_stats(client):
    # Make a request to generate some usage data
    client.post("/v1/query/parse", json={"query": "test"})

    resp = client.get("/v1/usage", headers=_admin_headers())
    assert resp.status_code == 200
    data = resp.json()
    assert "total_requests" in data
    assert "endpoints" in data


def test_usage_requires_admin(client):
    resp = client.get("/v1/usage")
    assert resp.status_code == 403


# ---------------------------------------------------------------------------
# Auth enforcement (when require_auth=True)
# ---------------------------------------------------------------------------

def test_inference_works_without_auth_by_default(client):
    """With require_auth=False (default), inference endpoints don't need a key."""
    resp = client.post("/v1/query/parse", json={"query": "test"})
    assert resp.status_code == 200


def test_auth_key_store_operations():
    """Unit test for APIKeyStore in isolation."""
    from app.auth import APIKeyStore

    with tempfile.TemporaryDirectory() as tmpdir:
        store = APIKeyStore(path=os.path.join(tmpdir, "keys.json"))

        # Create
        result = store.create_key(tier="pro", description="test")
        assert "raw_key" in result
        assert "key_id" in result

        # Validate
        meta = store.validate_key(result["raw_key"])
        assert meta is not None
        assert meta["tier"] == "pro"

        # Invalid key
        assert store.validate_key("sk-sam-invalid") is None

        # Revoke
        store.revoke_key(result["key_id"])
        assert store.validate_key(result["raw_key"]) is None

        # List
        keys = store.list_keys()
        assert len(keys) == 1
        assert keys[0]["revoked"] is True
