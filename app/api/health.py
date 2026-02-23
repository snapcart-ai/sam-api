"""Health check and API info endpoints."""

from fastapi import APIRouter, Depends

from app.config import settings
from app.dependencies import get_dataset
from app.schemas import HealthResponse, InfoResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["health"])
async def health_check():
    """Basic health check."""
    return HealthResponse()


@router.get("/v1/info", response_model=InfoResponse, tags=["health"])
async def api_info(dataset=Depends(get_dataset)):
    """API version and benchmark statistics."""
    summary = dataset.summary()
    return InfoResponse(
        app=settings.app_name,
        version=settings.app_version,
        benchmark=summary,
    )
