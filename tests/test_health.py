"""Tests for health and info endpoints."""


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_info(client):
    resp = client.get("/v1/info")
    assert resp.status_code == 200
    data = resp.json()
    assert data["app"] == "SAM API"
    assert "version" in data
    assert "benchmark" in data
    assert data["benchmark"]["total_tasks"] > 0
