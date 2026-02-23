"""Evaluation endpoints: score predictions against benchmark tasks."""

from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import get_dataset, get_evaluator
from app.schemas import (
    BenchmarkResultResponse,
    EvaluateBatchRequest,
    EvaluateSingleRequest,
    TaskResultResponse,
)

router = APIRouter()


@router.post("/single", response_model=TaskResultResponse)
async def evaluate_single(
    body: EvaluateSingleRequest,
    dataset=Depends(get_dataset),
    evaluator=Depends(get_evaluator),
):
    """Evaluate a single prediction against a task."""
    task = None
    for t in dataset.tasks:
        if t["task_id"] == body.task_id:
            task = t
            break

    if task is None:
        raise HTTPException(404, f"Task '{body.task_id}' not found")

    result = evaluator.evaluate(task, body.prediction)
    return TaskResultResponse(
        task_id=result.task_id,
        task_type=result.task_type,
        difficulty=result.difficulty,
        metrics=result.metrics,
        score=result.score,
    )


@router.post("", response_model=BenchmarkResultResponse)
async def evaluate_batch(
    body: EvaluateBatchRequest,
    dataset=Depends(get_dataset),
    evaluator=Depends(get_evaluator),
):
    """Evaluate a batch of predictions against their tasks.

    Returns aggregate scores by category, difficulty, and overall.
    """
    if len(body.task_ids) != len(body.predictions):
        raise HTTPException(
            400,
            f"Mismatch: {len(body.task_ids)} task_ids vs {len(body.predictions)} predictions",
        )

    # Build task lookup
    task_index = {t["task_id"]: t for t in dataset.tasks}
    tasks = []
    for tid in body.task_ids:
        if tid not in task_index:
            raise HTTPException(404, f"Task '{tid}' not found")
        tasks.append(task_index[tid])

    result = evaluator.evaluate_batch(tasks, body.predictions)
    return BenchmarkResultResponse(
        overall_score=result.overall_score,
        category_scores=result.category_scores,
        difficulty_scores=result.difficulty_scores,
        num_tasks=result.num_tasks,
        results=[
            TaskResultResponse(
                task_id=r.task_id,
                task_type=r.task_type,
                difficulty=r.difficulty,
                metrics=r.metrics,
                score=r.score,
            )
            for r in result.results
        ],
    )
