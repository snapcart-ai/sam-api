"""Admin endpoints — API key management and usage stats."""

from fastapi import APIRouter, Depends, HTTPException

from app.auth import require_admin
from app.dependencies import get_key_store, get_usage_tracker
from app.schemas import (
    CreateKeyRequest,
    CreateKeyResponse,
    KeyInfoResponse,
    KeyListResponse,
    UsageResponse,
)

router = APIRouter(tags=["admin"])


@router.post("/admin/keys", response_model=CreateKeyResponse)
async def create_api_key(
    body: CreateKeyRequest,
    _admin: None = Depends(require_admin),
):
    """Create a new API key (admin only)."""
    store = get_key_store()
    result = store.create_key(tier=body.tier, description=body.description)
    return CreateKeyResponse(**result)


@router.get("/admin/keys", response_model=KeyListResponse)
async def list_api_keys(
    _admin: None = Depends(require_admin),
):
    """List all API keys (admin only)."""
    store = get_key_store()
    keys = store.list_keys()
    return KeyListResponse(keys=[KeyInfoResponse(**k) for k in keys])


@router.delete("/admin/keys/{key_id}")
async def revoke_api_key(
    key_id: str,
    _admin: None = Depends(require_admin),
):
    """Revoke an API key (admin only)."""
    store = get_key_store()
    if not store.revoke_key(key_id):
        raise HTTPException(status_code=404, detail=f"Key {key_id} not found")
    return {"status": "revoked", "key_id": key_id}


@router.get("/usage", response_model=UsageResponse)
async def usage_stats(
    _admin: None = Depends(require_admin),
):
    """Get usage statistics (admin only)."""
    tracker = get_usage_tracker()
    return tracker.summary()
