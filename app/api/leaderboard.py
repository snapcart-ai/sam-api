"""Leaderboard: model rankings and comparison."""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.dependencies import get_leaderboard
from app.schemas import CompareResponse, LeaderboardEntryResponse, LeaderboardResponse

router = APIRouter()


@router.get("", response_model=LeaderboardResponse)
async def get_leaderboard_rankings(
    sort_by: str = Query("overall", description="Sort by 'overall' or a task type name"),
    lb=Depends(get_leaderboard),
):
    """Get ranked leaderboard entries."""
    ranked = lb.rank(sort_by=sort_by)
    entries = [
        LeaderboardEntryResponse(**e.to_dict())
        for e in ranked
    ]
    return LeaderboardResponse(entries=entries, total=len(entries), sort_by=sort_by)


@router.get("/compare", response_model=CompareResponse)
async def compare_models(
    model_a: str = Query(..., description="First model name"),
    model_b: str = Query(..., description="Second model name"),
    lb=Depends(get_leaderboard),
):
    """Compare two models side-by-side across categories and difficulties."""
    try:
        result = lb.compare(model_a, model_b)
    except ValueError as e:
        raise HTTPException(404, str(e))
    return CompareResponse(**result)


@router.get("/{model_name:path}", response_model=LeaderboardEntryResponse)
async def get_model_entry(model_name: str, lb=Depends(get_leaderboard)):
    """Get a single model's leaderboard entry."""
    entry = lb._find(model_name)
    if not entry:
        raise HTTPException(404, f"Model '{model_name}' not found on leaderboard")
    return LeaderboardEntryResponse(**entry.to_dict())
