"""Tests for inference endpoints (Phase 2)."""


def test_recommend(client):
    resp = client.post("/v1/recommend", json={
        "catalog": [
            {"product_id": "p1", "name": "Widget A", "price": 29.99, "rating": 4.5, "features": ["durable"]},
            {"product_id": "p2", "name": "Widget B", "price": 19.99, "rating": 3.8, "features": ["lightweight"]},
        ],
        "preferences": {"max_price": 30, "min_rating": 4.0},
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["task_type"] == "product_recommendation"
    assert "prediction" in data
    assert data["backend"] == "baseline"
    assert data["latency_ms"] >= 0


def test_compare(client):
    resp = client.post("/v1/compare", json={
        "products": [
            {"product_id": "p1", "name": "Phone A", "price": 699, "rating": 4.2, "features": ["5G"]},
            {"product_id": "p2", "name": "Phone B", "price": 599, "rating": 4.5, "features": ["5G", "waterproof"]},
        ],
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["task_type"] == "product_comparison"
    assert "winner" in data["prediction"]


def test_synthesize(client):
    resp = client.post("/v1/synthesize", json={
        "reviews": [
            {"rating": 5, "text": "Great product. Very happy.", "sentiment": "positive"},
            {"rating": 2, "text": "Broke after a week. Disappointed.", "sentiment": "negative"},
        ],
        "product": {"name": "Widget X"},
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["task_type"] == "review_synthesis"
    assert "average_rating" in data["prediction"]


def test_price_analyze(client):
    resp = client.post("/v1/price/analyze", json={
        "price_history": [
            {"date": "2025-01-01", "price": 100.0},
            {"date": "2025-02-01", "price": 95.0},
            {"date": "2025-03-01", "price": 90.0},
        ],
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["task_type"] == "price_analysis"
    assert "trend" in data["prediction"]


def test_purchase_decide(client):
    resp = client.post("/v1/purchase/decide", json={
        "options": [
            {"product_id": "p1", "name": "Laptop A", "price": 999, "rating": 4.3},
            {"product_id": "p2", "name": "Laptop B", "price": 799, "rating": 4.1},
        ],
        "user_profile": {"budget_range": [500, 1000]},
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["task_type"] == "purchase_decision"
    assert "decision" in data["prediction"]


def test_extract_attributes(client):
    resp = client.post("/v1/extract/attributes", json={
        "description": "The Samsung Galaxy S24 is a premium Electronics smartphone priced at $899.99 with 5G and waterproof features.",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["task_type"] == "attribute_extraction"
    assert "attributes" in data["prediction"]


def test_query_parse(client):
    resp = client.post("/v1/query/parse", json={
        "query": "best electronics under $500",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["task_type"] == "query_understanding"
    pred = data["prediction"]
    assert "intent" in pred


def test_personalize(client):
    resp = client.post("/v1/personalize", json={
        "candidates": [
            {"product_id": "p1", "name": "Item A", "price": 50, "rating": 4.5, "category": "Electronics"},
            {"product_id": "p2", "name": "Item B", "price": 30, "rating": 4.0, "category": "Home"},
        ],
        "user_profile": {
            "budget_range": [20, 60],
            "preferred_categories": ["Electronics"],
            "preferences": {"prefers_reviews_above": 4.0},
        },
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["task_type"] == "personalization"
    assert "ranked_products" in data["prediction"]


def test_chat_completions(client):
    resp = client.post("/v1/chat/completions", json={
        "messages": [
            {"role": "user", "content": "recommend best laptop under $1000"},
        ],
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["object"] == "chat.completion"
    assert len(data["choices"]) == 1
    assert data["choices"][0]["message"]["role"] == "assistant"


def test_recommend_empty_catalog(client):
    resp = client.post("/v1/recommend", json={
        "catalog": [],
        "preferences": {},
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["task_type"] == "product_recommendation"


def test_compare_minimal(client):
    resp = client.post("/v1/compare", json={
        "products": [
            {"product_id": "p1", "name": "A", "price": 10, "rating": 5},
        ],
    })
    assert resp.status_code == 200


def test_recommend_missing_required_field(client):
    resp = client.post("/v1/recommend", json={
        "preferences": {"max_price": 50},
    })
    assert resp.status_code == 422


def test_inference_response_shape(client):
    resp = client.post("/v1/query/parse", json={"query": "cheap headphones"})
    assert resp.status_code == 200
    data = resp.json()
    assert set(data.keys()) == {"task_type", "prediction", "model", "backend", "latency_ms"}


def test_chat_completions_response_shape(client):
    resp = client.post("/v1/chat/completions", json={
        "messages": [{"role": "user", "content": "hello"}],
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "id" in data
    assert "created" in data
    assert "model" in data
    assert "choices" in data
    assert "usage" in data
