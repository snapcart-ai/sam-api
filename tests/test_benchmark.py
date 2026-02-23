"""Tests for benchmark task endpoints."""


def test_list_tasks_default(client):
    resp = client.get("/v1/benchmark/tasks")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] > 0
    assert len(data["tasks"]) <= 50  # default limit
    assert data["offset"] == 0


def test_list_tasks_filter_type(client):
    resp = client.get("/v1/benchmark/tasks?task_type=product_recommendation&limit=5")
    assert resp.status_code == 200
    data = resp.json()
    for task in data["tasks"]:
        assert task["task_type"] == "product_recommendation"


def test_list_tasks_filter_difficulty(client):
    resp = client.get("/v1/benchmark/tasks?difficulty=hard&limit=5")
    assert resp.status_code == 200
    for task in resp.json()["tasks"]:
        assert task["difficulty"] == "hard"


def test_list_tasks_filter_split(client):
    resp = client.get("/v1/benchmark/tasks?split=test&limit=5")
    assert resp.status_code == 200
    assert resp.json()["total"] > 0


def test_list_tasks_pagination(client):
    resp = client.get("/v1/benchmark/tasks?offset=10&limit=3")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["tasks"]) == 3
    assert data["offset"] == 10


def test_list_tasks_invalid_type(client):
    resp = client.get("/v1/benchmark/tasks?task_type=nonexistent")
    assert resp.status_code == 400


def test_get_task_by_id(client):
    # First get a valid task_id
    listing = client.get("/v1/benchmark/tasks?limit=1").json()
    task_id = listing["tasks"][0]["task_id"]

    resp = client.get(f"/v1/benchmark/tasks/{task_id}")
    assert resp.status_code == 200
    assert resp.json()["task_id"] == task_id


def test_get_task_not_found(client):
    resp = client.get("/v1/benchmark/tasks/nonexistent_id")
    assert resp.status_code == 404


def test_benchmark_stats(client):
    resp = client.get("/v1/benchmark/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_tasks"] > 0
    assert "task_type_counts" in data
    assert "difficulty_counts" in data
    assert "splits" in data
    assert "task_types" in data
    assert "difficulties" in data
