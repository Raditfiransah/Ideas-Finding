"""
FastAPI dependency injection (:mod:`FastAPI Depends`).

Provides factories for database sessions, Redis connections, settings, and
core application services.  Every dependency is async-safe and leverages
the module-level ``settings`` singleton.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Annotated, Any

from fastapi import Depends, Request
from loguru import logger
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import Settings, settings as _app_settings

# ── Database engine (lazy initialisation) ─────────────────────────────────

_engine = None
_async_session_factory = None


def _get_engine():
    """Return a lazily-created async SQLAlchemy engine."""
    global _engine
    if _engine is None:
        _engine = create_async_engine(
            _app_settings.DATABASE_URL,
            pool_size=_app_settings.DB_POOL_SIZE,
            max_overflow=_app_settings.DB_MAX_OVERFLOW,
            echo=_app_settings.DEBUG,
        )
        logger.info("Database engine created for {!r}", _app_settings.DATABASE_URL)
    return _engine


def _get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Return a lazily-created async session factory."""
    global _async_session_factory
    if _async_session_factory is None:
        _async_session_factory = async_sessionmaker(
            bind=_get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return _async_session_factory


# ── Public dependencies ───────────────────────────────────────────────────


@asynccontextmanager
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Provide an async database session inside a request lifespan.

    Yields an :class:`AsyncSession` that is automatically committed on success
    and rolled back on failure.  Use with ``async with get_db() as session``
    or, more commonly, as a FastAPI dependency::

        @router.get("/items")
        async def list_items(db: AsyncSession = Depends(get_db)):
            ...
    """
    factory = _get_session_factory()
    session: AsyncSession = factory()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()


async def get_redis() -> AsyncGenerator:
    """Return an async Redis client.

    The client is created on every call.  In production you may want to
    maintain a connection pool; this simple form is sufficient for MVP.
    """
    import redis.asyncio as aioredis

    client = aioredis.from_url(
        _app_settings.REDIS_URL,
        decode_responses=True,
    )
    try:
        yield client
    finally:
        await client.aclose()


async def get_settings() -> Settings:
    """Return the application settings singleton.

    Usage: ``settings: Settings = Depends(get_settings)``
    """
    return _app_settings


async def get_llm_service():
    """Factory dependency that returns an LLM provider instance.

    The returned instance is determined by ``settings.LLM_DEFAULT_PROVIDER``.
    Uses the :class:`app.services.llm.LLMFactory` to create the provider.

    Raises :class:`app.core.exceptions.ConfigurationError` for unknown
    providers.
    """
    from app.services.llm import LLMFactory

    try:
        return LLMFactory.create(_app_settings.LLM_DEFAULT_PROVIDER)
    except ValueError as exc:
        from app.core.exceptions import ConfigurationError
        raise ConfigurationError(str(exc)) from exc


async def get_session_service():
    """Factory dependency for the deliberation runner service.

    Returns a :class:`app.services.orchestrator.DeliberationRunner` instance.
    """
    from app.services.orchestrator import DeliberationRunner

    return DeliberationRunner


# ── Redis / Cache dependencies ───────────────────────────────────────────


async def get_redis_manager(request: Request):
    """Return the application-wide :class:`RedisManager` instance.

    The manager is initialised during application startup and stored in
    ``app.state.redis_manager``.  Falls back to a fresh instance (with
    in-memory storage) when not yet initialised — this allows unit and
    integration tests to run without triggering the full lifespan.
    """
    redis = getattr(request.app.state, "redis_manager", None)
    if redis is None:
        from app.services.cache.redis_manager import RedisManager
        redis = RedisManager()
        await redis.init()
        request.app.state.redis_manager = redis
    return redis


async def get_session_store(
    redis_manager=Depends(get_redis_manager),
):
    """Return a :class:`SessionStore` instance backed by the Redis manager."""
    from app.services.cache.session_store import SessionStore

    return SessionStore(redis_manager)


# ── Qdrant / Vector dependencies ─────────────────────────────────────────


async def get_qdrant_manager(request: Request):
    """Return the application-wide :class:`QdrantManager` instance.

    Falls back to a fresh instance (with in-memory storage) when not yet
    initialised — this allows unit and integration tests to run without
    triggering the full lifespan.
    """
    qm = getattr(request.app.state, "qdrant_manager", None)
    if qm is None:
        from app.services.vector.qdrant_manager import QdrantManager
        qm = QdrantManager()
        await qm.init()
        request.app.state.qdrant_manager = qm
    return qm


async def get_collection_manager(
    qdrant_manager=Depends(get_qdrant_manager),
):
    """Return a :class:`CollectionManager` instance."""
    from app.services.vector.collection_manager import CollectionManager

    return CollectionManager(qdrant_manager)


async def get_semantic_search(
    qdrant_manager=Depends(get_qdrant_manager),
):
    """Return a :class:`SemanticSearch` instance."""
    from app.services.vector.semantic_search import SemanticSearch

    return SemanticSearch(qdrant_manager)


# ── Embedding dependency ─────────────────────────────────────────────────


async def get_embedding_service(request: Request):
    """Return the application-wide :class:`EmbeddingService` instance.

    Falls back to a fresh instance when not yet initialised — this allows
    unit and integration tests to run without triggering the full lifespan.
    """
    svc = getattr(request.app.state, "embedding_service", None)
    if svc is None:
        from app.services.llm.embedding_service import EmbeddingService
        svc = EmbeddingService(
            provider="openai",
            cache_size=100,
        )
        request.app.state.embedding_service = svc
    return svc


# ── Memory dependency ────────────────────────────────────────────────────


async def get_memory_service(
    redis_manager=Depends(get_redis_manager),
    qdrant_manager=Depends(get_qdrant_manager),
):
    """Return a :class:`MemoryService` instance."""
    from app.services.memory.memory_service import MemoryService

    return MemoryService(redis_manager, qdrant_manager)


# ── Snapshot dependency ──────────────────────────────────────────────────


async def get_snapshot_service(
    redis_manager=Depends(get_redis_manager),
):
    """Return a :class:`SnapshotService` instance."""
    from app.services.history.snapshot_service import SnapshotService

    return SnapshotService(redis_manager)


async def get_diff_service():
    """Return a :class:`DiffService` instance."""
    from app.services.history.diff_service import DiffService

    return DiffService()


# ── Auth dependencies ────────────────────────────────────────────────────


async def get_current_user(request: Request) -> dict[str, Any]:
    """Extract and validate the current user from the request.

    Returns a dict with ``role`` and ``key`` fields.
    Delegates to ``app.core.security.get_current_user``.
    """
    from app.core.security import get_current_user as _get_user

    return await _get_user(request)


async def require_admin(user: dict = Depends(get_current_user)) -> dict[str, Any]:
    """Dependency that ensures the user has admin role.

    Raises ``HTTPException(403)`` if not admin.
    """
    from app.core.security import require_admin as _require_admin

    return await _require_admin(user)


# ── Re-exported type aliases for convenience ──────────────────────────────

DbSession = Annotated[AsyncSession, Depends(get_db)]
"""Type alias for an injected database session: ``db: DbSession``."""
