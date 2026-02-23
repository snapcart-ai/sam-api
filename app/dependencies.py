"""Shared dependencies: dataset, evaluator, leaderboard, adapter, auth, and rate limiter singletons.

Loaded once at startup via FastAPI lifespan, then injected into endpoints.
"""

import sys
from pathlib import Path

# Add sam-bench to sys.path so we can import sam_bench and evaluation.
# Override with SAM_BENCH_ROOT env var if sam-bench is installed elsewhere.
import os
_BENCH_ROOT = os.environ.get(
    "SAM_BENCH_ROOT",
    str(Path(__file__).resolve().parent.parent.parent / "sam-bench"),
)
if _BENCH_ROOT not in sys.path:
    sys.path.insert(0, _BENCH_ROOT)

from sam_bench.datasets import SAMBenchDataset
from sam_bench.evaluator import Evaluator
from sam_bench.leaderboard import Leaderboard

# Module-level singletons (initialized in lifespan)
_dataset: SAMBenchDataset | None = None
_evaluator: Evaluator | None = None
_leaderboard: Leaderboard | None = None

# Phase 2 singletons
_adapter = None  # BaseAdapter
_key_store = None  # APIKeyStore
_rate_limiter = None  # SlidingWindowLimiter
_usage_tracker = None  # UsageTracker


def init_dependencies(data_dir: str) -> None:
    """Initialize all singletons. Called once at startup."""
    global _dataset, _evaluator, _leaderboard
    global _adapter, _key_store, _rate_limiter, _usage_tracker

    _dataset = SAMBenchDataset(data_dir=data_dir).load()
    _evaluator = Evaluator()

    leaderboard_dir = Path(data_dir) / "leaderboard"
    _leaderboard = Leaderboard(storage_dir=str(leaderboard_dir)).load()

    # Phase 2 — adapter, auth, rate limiting, usage
    from app.config import settings
    from evaluation.adapters import get_adapter
    from app.auth import APIKeyStore
    from app.rate_limiter import SlidingWindowLimiter
    from app.usage import UsageTracker

    _adapter = get_adapter(settings.default_backend, model=settings.default_model)
    _key_store = APIKeyStore(settings.api_keys_path)
    _rate_limiter = SlidingWindowLimiter()
    _usage_tracker = UsageTracker()


def shutdown_dependencies() -> None:
    """Clean up singletons. Called at shutdown."""
    global _adapter
    if _adapter is not None and hasattr(_adapter, "teardown"):
        _adapter.teardown()
        _adapter = None


# -- Phase 1 getters --

def get_dataset() -> SAMBenchDataset:
    assert _dataset is not None, "Dataset not initialized — check lifespan"
    return _dataset


def get_evaluator() -> Evaluator:
    assert _evaluator is not None, "Evaluator not initialized — check lifespan"
    return _evaluator


def get_leaderboard() -> Leaderboard:
    assert _leaderboard is not None, "Leaderboard not initialized — check lifespan"
    return _leaderboard


# -- Phase 2 getters --

def get_adapter():
    assert _adapter is not None, "Adapter not initialized — check lifespan"
    return _adapter


def get_key_store():
    assert _key_store is not None, "Key store not initialized — check lifespan"
    return _key_store


def get_rate_limiter():
    assert _rate_limiter is not None, "Rate limiter not initialized — check lifespan"
    return _rate_limiter


def get_usage_tracker():
    assert _usage_tracker is not None, "Usage tracker not initialized — check lifespan"
    return _usage_tracker
