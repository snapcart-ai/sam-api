"""API key authentication — file-based key store and FastAPI dependency."""

import hashlib
import json
import secrets
import time
from pathlib import Path
from typing import Any

from fastapi import Depends, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings

_bearer_scheme = HTTPBearer(auto_error=False)


class APIKeyStore:
    """File-backed API key store.

    Keys are stored as {key_id: {hash, tier, created_at, revoked}} in a
    JSON file.  The raw key is only returned once at creation time.
    """

    def __init__(self, path: str | None = None):
        self.path = Path(path or settings.api_keys_path)
        self._keys: dict[str, dict[str, Any]] = {}
        self._load()

    # -- persistence --

    def _load(self) -> None:
        if self.path.exists():
            self._keys = json.loads(self.path.read_text())

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self._keys, indent=2))

    # -- public API --

    def create_key(self, tier: str = "free", description: str = "") -> dict[str, str]:
        """Create a new API key.  Returns {key_id, raw_key, tier}."""
        raw_key = f"sk-sam-{secrets.token_urlsafe(32)}"
        key_id = f"key-{secrets.token_urlsafe(8)}"
        self._keys[key_id] = {
            "hash": self._hash(raw_key),
            "tier": tier,
            "description": description,
            "created_at": time.time(),
            "revoked": False,
        }
        self._save()
        return {"key_id": key_id, "raw_key": raw_key, "tier": tier}

    def validate_key(self, raw_key: str) -> dict[str, Any] | None:
        """Return key metadata if valid, else None."""
        h = self._hash(raw_key)
        for key_id, meta in self._keys.items():
            if meta["hash"] == h and not meta["revoked"]:
                return {"key_id": key_id, **meta}
        return None

    def revoke_key(self, key_id: str) -> bool:
        if key_id not in self._keys:
            return False
        self._keys[key_id]["revoked"] = True
        self._save()
        return True

    def list_keys(self) -> list[dict[str, Any]]:
        return [
            {"key_id": kid, "tier": m["tier"], "description": m.get("description", ""),
             "created_at": m["created_at"], "revoked": m["revoked"]}
            for kid, m in self._keys.items()
        ]

    # -- helpers --

    @staticmethod
    def _hash(raw_key: str) -> str:
        return hashlib.sha256(raw_key.encode()).hexdigest()


# ---------------------------------------------------------------------------
# FastAPI dependencies
# ---------------------------------------------------------------------------

def require_api_key(
    credentials: HTTPAuthorizationCredentials | None = Security(_bearer_scheme),
) -> dict[str, Any] | None:
    """Dependency: validate Bearer token when auth is required.

    Returns key metadata dict, or None if auth is disabled.
    """
    if not settings.require_auth:
        return None

    if credentials is None:
        raise HTTPException(status_code=401, detail="Missing API key")

    from app.dependencies import get_key_store
    store = get_key_store()

    meta = store.validate_key(credentials.credentials)
    if meta is None:
        raise HTTPException(status_code=401, detail="Invalid or revoked API key")
    return meta


def require_admin(
    credentials: HTTPAuthorizationCredentials | None = Security(_bearer_scheme),
) -> None:
    """Dependency: require the admin API key (always enforced)."""
    if credentials is None or credentials.credentials != settings.admin_api_key:
        raise HTTPException(status_code=403, detail="Admin access required")
