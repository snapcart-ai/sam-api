"""Tests for leaderboard endpoints."""


def test_get_leaderboard(client):
    resp = client.get("/v1/leaderboard")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] > 0
    assert data["sort_by"] == "overall"
    # Entries should be sorted descending by overall score
    scores = [e["overall_score"] for e in data["entries"]]
    assert scores == sorted(scores, reverse=True)


def test_get_leaderboard_sort_by_category(client):
    resp = client.get("/v1/leaderboard?sort_by=price_analysis")
    assert resp.status_code == 200
    data = resp.json()
    assert data["sort_by"] == "price_analysis"


def test_get_model_entry(client):
    # Get first model name from leaderboard
    lb = client.get("/v1/leaderboard").json()
    model_name = lb["entries"][0]["model_name"]

    resp = client.get(f"/v1/leaderboard/{model_name}")
    assert resp.status_code == 200
    entry = resp.json()
    assert entry["model_name"] == model_name
    assert "category_scores" in entry
    assert "difficulty_scores" in entry


def test_get_model_not_found(client):
    resp = client.get("/v1/leaderboard/nonexistent_model")
    assert resp.status_code == 404


def test_compare_models(client):
    lb = client.get("/v1/leaderboard").json()
    entries = lb["entries"]
    if len(entries) < 2:
        return  # Skip if fewer than 2 models
    model_a = entries[0]["model_name"]
    model_b = entries[1]["model_name"]

    resp = client.get(f"/v1/leaderboard/compare?model_a={model_a}&model_b={model_b}")
    assert resp.status_code == 200
    data = resp.json()
    assert model_a in data["models"]
    assert model_b in data["models"]
    assert "overall" in data
    assert "by_category" in data
    assert "by_difficulty" in data


def test_compare_model_not_found(client):
    resp = client.get("/v1/leaderboard/compare?model_a=nonexistent&model_b=also_nonexistent")
    assert resp.status_code == 404
