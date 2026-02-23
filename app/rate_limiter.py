"""In-memory sliding-window rate limiter with per-key tier-based limits."""

import time
from collections import defaultdict
from typing import Any

from fastapi import Depends, HTTPException
from starlette.responses import Response

from app.auth import require_api_key
from app.config import settings


def _get_key_meta(key_meta: dict[str, Any] | None = Depends(require_api_key)):
    """Thin wrapper so check_rate_limit re-uses the auth dependency."""
    return key_meta

# Requests per hour by tier
TIER_LIMITS: dict[str, int | None] = {
    "free": 100,
    "pro": 1000,
    "enterprise": None,  # unlimited
}


class SlidingWindowLimiter:
    """Per-key sliding-window rate limiter (in-memory).

    Tracks timestamps of requests per key_id within a 1-hour window.
    """

    def __init__(self, window_seconds: int = 3600):
        self.window = window_seconds
        self._requests: dict[str, list[float]] = defaultdict(list)

    def check(self, key_id: str, tier: str) -> dict[str, Any]:
        """Check if key_id is within rate limits.

        Returns:
            Dict with limit, remaining, reset info.

        Raises:
            Nothing — raises are handled by the dependency.
        """
        limit = TIER_LIMITS.get(tier)
        now = time.time()

        if limit is None:
            return {"limit": -1, "remaining": -1, "reset": 0}

        # Prune expired entries
        cutoff = now - self.window
        timestamps = self._requests[key_id]
        self._requests[key_id] = [t for t in timestamps if t > cutoff]

        current_count = len(self._requests[key_id])
        remaining = max(0, limit - current_count)
        reset = int(cutoff + self.window)

        if current_count >= limit:
            return {"limit": limit, "remaining": 0, "reset": reset, "exceeded": True}

        # Record this request
        self._requests[key_id].append(now)
        return {"limit": limit, "remaining": remaining - 1, "reset": reset, "exceeded": False}


def check_rate_limit(
    response: Response,
    key_meta: dict[str, Any] | None = Depends(_get_key_meta),
) -> None:
    """Dependency: enforce rate limits and set response headers.

    Wired after require_api_key via Depends so key_meta is automatically resolved.
    """
    if not settings.rate_limit_enabled or key_meta is None:
        return

    from app.dependencies import get_rate_limiter
    limiter = get_rate_limiter()

    result = limiter.check(key_meta["key_id"], key_meta.get("tier", "free"))

    # Always set rate-limit headers
    if result["limit"] != -1:
        response.headers["X-RateLimit-Limit"] = str(result["limit"])
        response.headers["X-RateLimit-Remaining"] = str(max(0, result["remaining"]))
        response.headers["X-RateLimit-Reset"] = str(result["reset"])

    if result.get("exceeded"):
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Upgrade your tier or wait.",
        )
