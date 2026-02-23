"""SAM API — FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import benchmark, evaluation, health, leaderboard
from app.api import inference, admin
from app.config import settings
from app.dependencies import init_dependencies, shutdown_dependencies, get_usage_tracker
from app.usage import UsageMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load benchmark data and leaderboard at startup."""
    init_dependencies(settings.sam_bench_data_dir)
    yield
    shutdown_dependencies()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="REST API for the SAM-Bench shopping AI benchmark — tasks, evaluation, and leaderboard.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(benchmark.router, prefix="/v1/benchmark", tags=["benchmark"])
app.include_router(leaderboard.router, prefix="/v1/leaderboard", tags=["leaderboard"])
app.include_router(evaluation.router, prefix="/v1/evaluate", tags=["evaluation"])
app.include_router(inference.router, prefix="/v1", tags=["inference"])
app.include_router(admin.router, prefix="/v1", tags=["admin"])


def _add_usage_middleware() -> None:
    """Add usage tracking middleware after dependencies are available.

    We define this as a startup hook because the UsageMiddleware needs
    the tracker singleton, but middleware must be registered before the
    first request.  We create a tracker eagerly here — init_dependencies
    will replace _usage_tracker with the real one.
    """
    from app.usage import UsageTracker
    # Use a lightweight tracker that gets swapped during lifespan init.
    # The middleware holds a reference, so we use the module-level getter.
    class _ProxyTracker(UsageTracker):
        def record(self, endpoint: str, latency_ms: float) -> None:
            try:
                real = get_usage_tracker()
                real.record(endpoint, latency_ms)
            except AssertionError:
                pass  # Not yet initialized
    app.add_middleware(UsageMiddleware, tracker=_ProxyTracker())


_add_usage_middleware()
