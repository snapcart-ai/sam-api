"""Usage tracking — in-memory request counter + latency stats."""

import time
from collections import defaultdict
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class UsageTracker:
    """Tracks per-endpoint request counts and latency."""

    def __init__(self) -> None:
        self._counts: dict[str, int] = defaultdict(int)
        self._latencies: dict[str, list[float]] = defaultdict(list)
        self._total: int = 0

    def record(self, endpoint: str, latency_ms: float) -> None:
        self._counts[endpoint] += 1
        self._latencies[endpoint].append(latency_ms)
        self._total += 1

    def summary(self) -> dict[str, Any]:
        endpoints: dict[str, Any] = {}
        for ep, count in self._counts.items():
            lats = self._latencies[ep]
            endpoints[ep] = {
                "count": count,
                "avg_latency_ms": round(sum(lats) / len(lats), 2) if lats else 0,
                "min_latency_ms": round(min(lats), 2) if lats else 0,
                "max_latency_ms": round(max(lats), 2) if lats else 0,
            }
        return {"total_requests": self._total, "endpoints": endpoints}

    def reset(self) -> None:
        self._counts.clear()
        self._latencies.clear()
        self._total = 0


class UsageMiddleware(BaseHTTPMiddleware):
    """ASGI middleware that records request latency per endpoint."""

    def __init__(self, app: Any, tracker: UsageTracker) -> None:
        super().__init__(app)
        self.tracker = tracker

    async def dispatch(self, request: Request, call_next: Any) -> Response:
        start = time.perf_counter()
        response: Response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        endpoint = f"{request.method} {request.url.path}"
        self.tracker.record(endpoint, elapsed_ms)
        return response
