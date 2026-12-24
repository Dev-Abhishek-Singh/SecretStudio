"""Pytest fixtures shared across the test suite."""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.limiter import limiter
from app.main import create_app


@pytest.fixture(autouse=True)
def _reset_limiter_and_settings() -> Generator[None]:
    """Reset rate-limiter storage and cached settings before each test."""
    get_settings.cache_clear()
    limiter.reset()
    yield
    get_settings.cache_clear()
    limiter.reset()


@pytest.fixture
def client() -> Generator[TestClient]:
    """Provide a FastAPI TestClient configured for testing."""
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client
