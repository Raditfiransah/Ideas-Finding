"""
Pytest fixtures for ADE Backend tests.

Provides mocked dependencies, app client, and helper objects so that
tests can run without external services (Redis, Qdrant, PostgreSQL).
"""

from __future__ import annotations

from typing import Any, AsyncGenerator, Generator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings


# ── Override settings for tests ──────────────────────────────────────────

@pytest.fixture(autouse=True)
def override_settings() -> Generator:
    """Override application settings for the duration of a test.

    Modifies the **real** ``Settings`` singleton in-place so that every
    module referencing ``app.core.config.settings`` sees the overridden
    values.  This avoids ``unittest.mock.patch`` problems where modules
    imported before the patch hold stale local references.
    """
    from app.core.config import settings

    # ── Save original values ───────────────────────────────────────────
    _original: dict[str, object] = {}

    def _set(key: str, value: object) -> None:
        _original[key] = getattr(settings, key, None)
        setattr(settings, key, value)

    # ── Apply overrides ────────────────────────────────────────────────
    _set("API_KEY_ENABLED", False)
    _set("RATE_LIMIT_ENABLED", False)
    _set("METRICS_ENABLED", False)
    _set("OPENAI_API_KEY", None)
    _set("REDIS_URL", "redis://localhost:6379/0")
    _set("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    _set("LLM_DEFAULT_PROVIDER", "openai")

    # Settings used by pipeline services (must be real numbers/strings)
    _set("SIMILARITY_THRESHOLD", 0.75)
    _set("SNAPSHOT_MAX_PER_SESSION", 50)
    _set("QDRANT_HOST", "localhost")
    _set("QDRANT_PORT", 6333)
    _set("QDRANT_GRPC_PORT", 6334)
    _set("RANKING_WEIGHT_NOVELTY", 0.15)
    _set("RANKING_WEIGHT_FEASIBILITY", 0.25)
    _set("RANKING_WEIGHT_CONFIDENCE", 1.0)
    _set("RANKING_WEIGHT_SUPPORT", 0.8)
    _set("RANKING_WEIGHT_EVIDENCE", 0.7)
    _set("RANKING_WEIGHT_SCALABILITY", 0.4)
    _set("RANKING_WEIGHT_RISK_PENALTY", -0.9)
    _set("RANKING_WEIGHT_COST_PENALTY", -0.7)

    yield

    # ── Restore original values ────────────────────────────────────────
    for key, value in _original.items():
        setattr(settings, key, value)


# ── Redis Manager mock ──────────────────────────────────────────────────

@pytest.fixture
def redis_manager():
    """Return a RedisManager-like object that always uses in-memory fallback.

    The real RedisManager already falls back to ``_local_cache`` when
    Redis is unavailable, so we just ensure ``_available`` is ``False``.
    """
    from app.services.cache.redis_manager import RedisManager

    rm = RedisManager()
    rm._available = False
    rm._local_cache = {}
    return rm


@pytest.fixture
def session_store(redis_manager):
    """Return a SessionStore backed by an unavailable Redis (-> in-memory fallback)."""
    from app.services.cache.session_store import SessionStore

    store = SessionStore(redis_manager)
    store._local_cache = {}
    store._local_events = {}
    return store


# ── Qdrant Manager mock ────────────────────────────────────────────────

@pytest.fixture
def qdrant_manager():
    """Return a QdrantManager that uses in-memory fallback."""
    from app.services.vector.qdrant_manager import QdrantManager

    qm = QdrantManager()
    qm._available = False
    qm._collections = {}
    return qm


# ── Embedding Service mock ─────────────────────────────────────────────

@pytest.fixture
def embedding_service():
    """Return an EmbeddingService that returns deterministic mock vectors."""
    from app.services.llm.embedding_service import EmbeddingService

    svc = EmbeddingService(provider="openai", cache_size=100)
    # Clear any cached embeddings between tests
    return svc


# ── Agent Registry ─────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def reset_agent_registry():
    """Reset the AgentRegistry singleton to defaults before each test."""
    from app.services.agent.registry import agent_registry

    agent_registry.reset_to_defaults()
    yield


# ── FastAPI TestClient ─────────────────────────────────────────────────

@pytest.fixture
def app() -> FastAPI:
    """Create a fresh FastAPI application for testing.

    Uses ``create_app()`` so the full middleware stack is in place.
    """
    from app.main import create_app

    return create_app()


@pytest.fixture
def client(app: FastAPI) -> Generator:
    """Return a synchronous TestClient for the FastAPI app."""
    from fastapi.testclient import TestClient

    with TestClient(app) as c:
        yield c


@pytest.fixture
async def async_client(app: FastAPI) -> AsyncGenerator[AsyncClient, None]:
    """Return an async HTTPX client for the FastAPI app."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


# ── Auth helpers ───────────────────────────────────────────────────────

@pytest.fixture
def auth_headers() -> dict[str, str]:
    """Return headers for an authenticated user request."""
    return {}


@pytest.fixture
def admin_auth_headers() -> dict[str, str]:
    """Return headers for an admin-authenticated request."""
    return {"X-API-Key": "admin-key"}
