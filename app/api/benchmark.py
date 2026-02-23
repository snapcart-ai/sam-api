"""Benchmark task listing, filtering, and statistics."""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.dependencies import get_dataset
from app.schemas import BenchmarkStatsResponse, TaskListResponse, TaskResponse

router = APIRouter()

# Import constants via the same sys.path trick used in dependencies
from sam_bench.tasks import DIFFICULTIES, TASK_TYPES


@router.get("/tasks", response_model=TaskListResponse)
async def list_tasks(
    task_type: str | None = Query(None, description="Filter by task type"),
    difficulty: str | None = Query(None, description="Filter by difficulty"),
    split: str | None = Query(None, description="Filter by split (train/validation/test)"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(50, ge=1, le=500, description="Page size"),
    dataset=Depends(get_dataset),
):
    """List and filter benchmark tasks with pagination."""
    if task_type and task_type not in TASK_TYPES:
        raise HTTPException(400, f"Unknown task_type '{task_type}'. Valid: {TASK_TYPES}")
    if difficulty and difficulty not in DIFFICULTIES:
        raise HTTPException(400, f"Unknown difficulty '{difficulty}'. Valid: {DIFFICULTIES}")
    if split and split not in ("train", "validation", "test"):
        raise HTTPException(400, "split must be one of: train, validation, test")

    filtered = dataset.filter(split=split, task_type=task_type, difficulty=difficulty)
    total = len(filtered)
    page = filtered[offset : offset + limit]

    return TaskListResponse(
        tasks=[TaskResponse(**t) for t in page],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/tasks/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str, dataset=Depends(get_dataset)):
    """Get a single task by ID."""
    for task in dataset.tasks:
        if task["task_id"] == task_id:
            return TaskResponse(**task)
    raise HTTPException(404, f"Task '{task_id}' not found")


@router.get("/stats", response_model=BenchmarkStatsResponse)
async def benchmark_stats(dataset=Depends(get_dataset)):
    """Dataset summary: counts by type, difficulty, and split."""
    summary = dataset.summary()
    return BenchmarkStatsResponse(
        task_types=list(TASK_TYPES),
        difficulties=list(DIFFICULTIES),
        **summary,
    )
