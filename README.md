# SAM API - Backend & Model Serving

FastAPI server for the SAM-Bench benchmark — serves tasks, leaderboard, and evaluation scoring.

## Quick Start

```bash
cd sam-api

# Create virtual environment & install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run the server
uvicorn app.main:app --reload --port 8000

# Interactive API docs
open http://localhost:8000/docs
```

## API Endpoints

### Health & Info
```
GET  /health               # Health check
GET  /v1/info              # API version + benchmark stats
```

### Benchmark Tasks
```
GET  /v1/benchmark/tasks          # List/filter tasks (type, difficulty, split, pagination)
GET  /v1/benchmark/tasks/{id}     # Single task detail
GET  /v1/benchmark/stats          # Dataset summary (counts by type/difficulty/split)
```

### Leaderboard
```
GET  /v1/leaderboard              # Ranked model list (sortable by category)
GET  /v1/leaderboard/{model}      # Single model detail
GET  /v1/leaderboard/compare      # Compare two models side-by-side
```

### Evaluation
```
POST /v1/evaluate                 # Evaluate a batch of predictions
POST /v1/evaluate/single          # Evaluate a single prediction
```

## Examples

```bash
# Health check
curl http://localhost:8000/health

# Get benchmark stats
curl http://localhost:8000/v1/benchmark/stats

# List product recommendation tasks
curl "http://localhost:8000/v1/benchmark/tasks?task_type=product_recommendation&limit=5"

# Get leaderboard rankings
curl http://localhost:8000/v1/leaderboard

# Compare two models
curl "http://localhost:8000/v1/leaderboard/compare?model_a=GPT-4o&model_b=Claude%203.5%20Sonnet"

# Evaluate a prediction
curl -X POST http://localhost:8000/v1/evaluate/single \
  -H "Content-Type: application/json" \
  -d '{"task_id": "sam_bench_0001", "prediction": {"recommended_products": ["p1", "p2"]}}'
```

## Architecture

```
sam-api/
├── app/
│   ├── main.py          # FastAPI app entry point
│   ├── config.py        # Settings (env vars)
│   ├── schemas.py       # Pydantic request/response models
│   ├── dependencies.py  # Singleton dataset, evaluator, leaderboard
│   └── api/
│       ├── health.py       # /health, /v1/info
│       ├── benchmark.py    # /v1/benchmark/*
│       ├── leaderboard.py  # /v1/leaderboard/*
│       └── evaluation.py   # /v1/evaluate/*
├── tests/               # pytest test suite (22 tests)
├── requirements.txt
├── pyproject.toml
└── .env.example
```

## Testing

```bash
source .venv/bin/activate
pytest tests/ -v
```

## Tech Stack

- **Framework:** FastAPI + Uvicorn
- **Data:** Reads from [sam-bench](https://github.com/snapcart-ai/sam-bench) data directory (no database required)
- **Validation:** Pydantic v2
- **Testing:** pytest + FastAPI TestClient

## Configuration

Copy `.env.example` to `.env` and set `ADMIN_API_KEY` to a strong secret before running.

Set `SAM_BENCH_DATA_DIR` to point to your [sam-bench](https://github.com/snapcart-ai/sam-bench) data directory.
