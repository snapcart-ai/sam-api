"""Tests for evaluation endpoints."""


def test_evaluate_single(client):
    # Get a real task to evaluate against
    listing = client.get("/v1/benchmark/tasks?task_type=product_recommendation&limit=1").json()
    task = listing["tasks"][0]

    # Submit a prediction (use expected_output as a "perfect" prediction)
    resp = client.post(
        "/v1/evaluate/single",
        json={
            "task_id": task["task_id"],
            "prediction": task["expected_output"],
        },
    )
    assert resp.status_code == 200
    result = resp.json()
    assert result["task_id"] == task["task_id"]
    assert result["score"] >= 0
    assert "metrics" in result


def test_evaluate_single_empty_prediction(client):
    listing = client.get("/v1/benchmark/tasks?limit=1").json()
    task_id = listing["tasks"][0]["task_id"]

    resp = client.post(
        "/v1/evaluate/single",
        json={"task_id": task_id, "prediction": {}},
    )
    assert resp.status_code == 200
    assert resp.json()["score"] == 0.0


def test_evaluate_single_task_not_found(client):
    resp = client.post(
        "/v1/evaluate/single",
        json={"task_id": "nonexistent", "prediction": {}},
    )
    assert resp.status_code == 404


def test_evaluate_batch(client):
    listing = client.get("/v1/benchmark/tasks?limit=3").json()
    tasks = listing["tasks"]
    task_ids = [t["task_id"] for t in tasks]
    predictions = [t["expected_output"] for t in tasks]

    resp = client.post(
        "/v1/evaluate",
        json={"task_ids": task_ids, "predictions": predictions},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["num_tasks"] == 3
    assert data["overall_score"] >= 0
    assert "category_scores" in data
    assert "difficulty_scores" in data
    assert len(data["results"]) == 3


def test_evaluate_batch_mismatch(client):
    resp = client.post(
        "/v1/evaluate",
        json={"task_ids": ["a", "b"], "predictions": [{}]},
    )
    assert resp.status_code == 400
