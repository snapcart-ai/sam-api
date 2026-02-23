"""Shared test fixtures."""

import os

import pytest
from fastapi.testclient import TestClient

# Set admin key for tests before importing the app
os.environ.setdefault("ADMIN_API_KEY", "test-admin-key")

from app.main import app


@pytest.fixture(scope="session")
def client():
    """TestClient that triggers the lifespan (loads benchmark data)."""
    with TestClient(app) as c:
        yield c
