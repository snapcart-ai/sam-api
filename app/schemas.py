"""Pydantic request/response schemas for the SAM API."""

from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Health / Info
# ---------------------------------------------------------------------------

class HealthResponse(BaseModel):
    status: str = "ok"


class InfoResponse(BaseModel):
    app: str
    version: str
    benchmark: dict[str, Any]


# ---------------------------------------------------------------------------
# Benchmark / Tasks
# ---------------------------------------------------------------------------

class TaskResponse(BaseModel):
    task_id: str
    task_type: str
    difficulty: str
    input_data: dict[str, Any]
    expected_output: dict[str, Any]
    metadata: dict[str, Any] = {}


class TaskListResponse(BaseModel):
    tasks: list[TaskResponse]
    total: int
    offset: int
    limit: int


class BenchmarkStatsResponse(BaseModel):
    total_tasks: int
    task_type_counts: dict[str, int]
    difficulty_counts: dict[str, int]
    splits: dict[str, int]
    task_types: list[str]
    difficulties: list[str]


# ---------------------------------------------------------------------------
# Leaderboard
# ---------------------------------------------------------------------------

class LeaderboardEntryResponse(BaseModel):
    model_name: str
    overall_score: float
    category_scores: dict[str, float]
    difficulty_scores: dict[str, float]
    num_tasks: int
    metadata: dict[str, Any] = {}
    submitted_at: str


class LeaderboardResponse(BaseModel):
    entries: list[LeaderboardEntryResponse]
    total: int
    sort_by: str = "overall"


class CompareResponse(BaseModel):
    models: list[str]
    overall: dict[str, Any]
    by_category: dict[str, dict[str, Any]]
    by_difficulty: dict[str, dict[str, Any]]


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------

class TaskResultResponse(BaseModel):
    task_id: str
    task_type: str
    difficulty: str
    metrics: dict[str, float]
    score: float


class BenchmarkResultResponse(BaseModel):
    overall_score: float
    category_scores: dict[str, float]
    difficulty_scores: dict[str, float]
    num_tasks: int
    results: list[TaskResultResponse]


class EvaluateSingleRequest(BaseModel):
    task_id: str = Field(..., description="ID of the task to evaluate against")
    prediction: dict[str, Any] = Field(..., description="Model prediction dict")


class EvaluateBatchRequest(BaseModel):
    task_ids: list[str] = Field(..., description="Task IDs to evaluate against")
    predictions: list[dict[str, Any]] = Field(
        ..., description="Predictions in the same order as task_ids"
    )


# ---------------------------------------------------------------------------
# Backend config (shared by all inference requests)
# ---------------------------------------------------------------------------

class BackendConfig(BaseModel):
    """Optional per-request backend override."""
    backend: str | None = Field(None, description="Adapter backend (e.g. 'baseline', 'api')")
    model: str | None = Field(None, description="Model name within backend")
    api_base: str | None = Field(None, description="API base URL (for 'api' backend)")
    api_key: str | None = Field(None, description="API key (for 'api' backend)")


# ---------------------------------------------------------------------------
# Inference requests — one per task type
# ---------------------------------------------------------------------------

class RecommendRequest(BackendConfig):
    catalog: list[dict[str, Any]] = Field(..., description="Product catalog")
    preferences: dict[str, Any] = Field(default_factory=dict, description="User preferences")


class CompareRequest(BackendConfig):
    products: list[dict[str, Any]] = Field(..., description="Products to compare")
    criteria: list[str] = Field(default_factory=list, description="Comparison criteria")


class SynthesizeRequest(BackendConfig):
    reviews: list[dict[str, Any]] = Field(..., description="Reviews to synthesize")
    product: dict[str, Any] = Field(default_factory=dict, description="Product info")


class PriceAnalyzeRequest(BackendConfig):
    price_history: list[dict[str, Any]] = Field(..., description="Price history entries")
    product: dict[str, Any] = Field(default_factory=dict, description="Product info")


class PurchaseDecideRequest(BackendConfig):
    options: list[dict[str, Any]] = Field(..., description="Purchase options")
    user_profile: dict[str, Any] = Field(default_factory=dict, description="User profile")


class ExtractAttributesRequest(BackendConfig):
    description: str = Field(..., description="Product description text")


class QueryParseRequest(BackendConfig):
    query: str = Field(..., description="User search query")


class PersonalizeRequest(BackendConfig):
    candidates: list[dict[str, Any]] = Field(..., description="Candidate products")
    user_profile: dict[str, Any] = Field(default_factory=dict, description="User profile")


# ---------------------------------------------------------------------------
# Inference response (shared)
# ---------------------------------------------------------------------------

class InferenceResponse(BaseModel):
    task_type: str
    prediction: dict[str, Any]
    model: str
    backend: str
    latency_ms: float


# ---------------------------------------------------------------------------
# OpenAI-compatible chat completions
# ---------------------------------------------------------------------------

class ChatMessage(BaseModel):
    role: str
    content: str


class ChatCompletionRequest(BackendConfig):
    messages: list[ChatMessage] = Field(..., description="Chat messages")
    temperature: float = 0.0
    max_tokens: int = 1024


class ChatCompletionChoice(BaseModel):
    index: int
    message: ChatMessage
    finish_reason: str = "stop"


class ChatCompletionUsage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class ChatCompletionResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: list[ChatCompletionChoice]
    usage: ChatCompletionUsage = ChatCompletionUsage()


# ---------------------------------------------------------------------------
# Auth / API keys
# ---------------------------------------------------------------------------

class CreateKeyRequest(BaseModel):
    tier: str = Field("free", description="Key tier: free, pro, enterprise")
    description: str = Field("", description="Optional description")


class CreateKeyResponse(BaseModel):
    key_id: str
    raw_key: str
    tier: str


class KeyInfoResponse(BaseModel):
    key_id: str
    tier: str
    description: str
    created_at: float
    revoked: bool


class KeyListResponse(BaseModel):
    keys: list[KeyInfoResponse]


# ---------------------------------------------------------------------------
# Usage
# ---------------------------------------------------------------------------

class EndpointUsage(BaseModel):
    count: int
    avg_latency_ms: float
    min_latency_ms: float
    max_latency_ms: float


class UsageResponse(BaseModel):
    total_requests: int
    endpoints: dict[str, EndpointUsage]
