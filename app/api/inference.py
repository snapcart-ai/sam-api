"""Inference endpoints — shopping AI predictions via the adapter system."""

import asyncio
import json
import secrets
import time
from typing import Any

from fastapi import APIRouter, Depends
from starlette.responses import Response

from app.config import settings
from app.dependencies import get_adapter
from app.rate_limiter import check_rate_limit
from app.schemas import (
    ChatCompletionChoice,
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatCompletionUsage,
    ChatMessage,
    CompareRequest,
    ExtractAttributesRequest,
    InferenceResponse,
    PersonalizeRequest,
    PriceAnalyzeRequest,
    PurchaseDecideRequest,
    QueryParseRequest,
    RecommendRequest,
    SynthesizeRequest,
)

router = APIRouter(tags=["inference"])

# Map endpoint -> task_type
_TASK_TYPES = {
    "recommend": "product_recommendation",
    "compare": "product_comparison",
    "synthesize": "review_synthesis",
    "price_analyze": "price_analysis",
    "purchase_decide": "purchase_decision",
    "extract_attributes": "attribute_extraction",
    "query_parse": "query_understanding",
    "personalize": "personalization",
}


def _resolve_adapter(body: Any):
    """Return (adapter, backend_name, model_name) using per-request override or default."""
    if body.backend:
        from evaluation.adapters import get_adapter as _get
        kwargs: dict[str, Any] = {"model": body.model or settings.default_model}
        if body.api_base:
            kwargs["api_base"] = body.api_base
        if body.api_key:
            kwargs["api_key"] = body.api_key
        return _get(body.backend, **kwargs), body.backend, kwargs["model"]
    adapter = get_adapter()
    return adapter, settings.default_backend, settings.default_model


def _input_data(body: Any) -> dict[str, Any]:
    """Extract input_data from request, excluding backend config fields."""
    return body.model_dump(exclude={"backend", "model", "api_base", "api_key"})


async def _run_inference(body: Any, task_type: str) -> InferenceResponse:
    adapter, backend_name, model_name = _resolve_adapter(body)
    task = {"task_type": task_type, "input_data": _input_data(body)}
    start = time.perf_counter()
    prediction = await asyncio.to_thread(adapter.predict, task)
    latency_ms = (time.perf_counter() - start) * 1000.0
    return InferenceResponse(
        task_type=task_type,
        prediction=prediction,
        model=model_name,
        backend=backend_name,
        latency_ms=round(latency_ms, 2),
    )


# ---------------------------------------------------------------------------
# Inference endpoints
# ---------------------------------------------------------------------------

@router.post("/recommend", response_model=InferenceResponse)
async def recommend(body: RecommendRequest, _rl: None = Depends(check_rate_limit)):
    return await _run_inference(body, _TASK_TYPES["recommend"])


@router.post("/compare", response_model=InferenceResponse)
async def compare(body: CompareRequest, _rl: None = Depends(check_rate_limit)):
    return await _run_inference(body, _TASK_TYPES["compare"])


@router.post("/synthesize", response_model=InferenceResponse)
async def synthesize(body: SynthesizeRequest, _rl: None = Depends(check_rate_limit)):
    return await _run_inference(body, _TASK_TYPES["synthesize"])


@router.post("/price/analyze", response_model=InferenceResponse)
async def price_analyze(body: PriceAnalyzeRequest, _rl: None = Depends(check_rate_limit)):
    return await _run_inference(body, _TASK_TYPES["price_analyze"])


@router.post("/purchase/decide", response_model=InferenceResponse)
async def purchase_decide(body: PurchaseDecideRequest, _rl: None = Depends(check_rate_limit)):
    return await _run_inference(body, _TASK_TYPES["purchase_decide"])


@router.post("/extract/attributes", response_model=InferenceResponse)
async def extract_attributes(body: ExtractAttributesRequest, _rl: None = Depends(check_rate_limit)):
    return await _run_inference(body, _TASK_TYPES["extract_attributes"])


@router.post("/query/parse", response_model=InferenceResponse)
async def query_parse(body: QueryParseRequest, _rl: None = Depends(check_rate_limit)):
    return await _run_inference(body, _TASK_TYPES["query_parse"])


@router.post("/personalize", response_model=InferenceResponse)
async def personalize(body: PersonalizeRequest, _rl: None = Depends(check_rate_limit)):
    return await _run_inference(body, _TASK_TYPES["personalize"])


# ---------------------------------------------------------------------------
# OpenAI-compatible chat completions
# ---------------------------------------------------------------------------

@router.post("/chat/completions", response_model=ChatCompletionResponse)
async def chat_completions(body: ChatCompletionRequest, _rl: None = Depends(check_rate_limit)):
    """OpenAI-compatible chat endpoint that routes through the adapter system."""
    adapter, backend_name, model_name = _resolve_adapter(body)

    # Extract last user message as query
    user_messages = [m for m in body.messages if m.role == "user"]
    query = user_messages[-1].content if user_messages else ""

    task = {"task_type": "query_understanding", "input_data": {"query": query}}
    start = time.perf_counter()
    prediction = await asyncio.to_thread(adapter.predict, task)
    latency_ms = (time.perf_counter() - start) * 1000.0

    content = json.dumps(prediction) if prediction else '{"error": "No prediction available"}'

    return ChatCompletionResponse(
        id=f"chatcmpl-{secrets.token_urlsafe(12)}",
        created=int(time.time()),
        model=model_name,
        choices=[
            ChatCompletionChoice(
                index=0,
                message=ChatMessage(role="assistant", content=content),
            )
        ],
        usage=ChatCompletionUsage(),
    )
