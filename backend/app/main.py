"""
ADE Backend — FastAPI Application Entry Point.

Initialises the FastAPI application, registers middleware, includes
REST and WebSocket routers, and provides lifespan management for
database connections and other resources.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.api.routers import api_router
from app.api.websocket import websocket_endpoint
from app.core.config import settings
from app.core.exceptions import ADEError, ade_error_handler
from app.core.logging import setup_logging
from app.services.cache.redis_manager import RedisManager
from app.services.vector.qdrant_manager import QdrantManager
from app.services.llm.embedding_service import EmbeddingService


# ── Lifespan ───────────────────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """Application lifespan: startup / shutdown logic."""
    # ── Startup ────────────────────────────────────────────────────────────────
    setup_logging()
    logger.info("{} v{} starting up", settings.APP_NAME, settings.VERSION)
    logger.info("LLM default provider: {}", settings.LLM_DEFAULT_PROVIDER)
    logger.info("Database: {}", settings.DATABASE_URL.replace(":ade_password@", ":****@"))

    # ── Inisialisasi Redis ───────────────────────────────────────────────────
    redis_manager = RedisManager()
    await redis_manager.init()
    app.state.redis_manager = redis_manager
    logger.info("Redis manager initialized (available={})", redis_manager._available)

    # ── Inisialisasi Qdrant ──────────────────────────────────────────────────
    qdrant_manager = QdrantManager()
    await qdrant_manager.init()
    app.state.qdrant_manager = qdrant_manager
    logger.info("Qdrant manager initialized (available={})", qdrant_manager._available)

    # ── Inisialisasi Embedding Service ───────────────────────────────────────
    embedding_service = EmbeddingService(
        provider=settings.LLM_DEFAULT_PROVIDER,
        cache_size=settings.VECTOR_EMBEDDING_CACHE_SIZE,
    )
    app.state.embedding_service = embedding_service
    logger.info("Embedding service initialized (provider={})", settings.LLM_DEFAULT_PROVIDER)

    # ── Inisialisasi Collection Manager (Qdrant collections) ─────────────────
    await _init_collections(qdrant_manager)
    logger.info("Qdrant collections initialized")

    # ── Inisialisasi Prometheus Metrics ──────────────────────────────
    if settings.METRICS_ENABLED:
        try:
            from app.core.metrics import setup_metrics_instrumentator
            setup_metrics_instrumentator(app)
            logger.info("Prometheus metrics enabled at /metrics")
        except Exception as exc:
            logger.warning("Failed to initialize Prometheus metrics: {}", exc)

    yield

    # ── Shutdown ───────────────────────────────────────────────────────────────
    logger.info("{} shutting down", settings.APP_NAME)
    await redis_manager.close()
    await qdrant_manager.close()
    logger.info("Connections cleaned up")


async def _init_collections(qdrant: QdrantManager) -> None:
    """Create default Qdrant collections if they don't already exist."""
    from app.services.vector.collection_manager import CollectionManager

    manager = CollectionManager(qdrant)
    await manager.ensure_collections()


# ── Application Factory ────────────────────────────────────────────────────────


def create_app() -> FastAPI:
    """Build and return the configured FastAPI application."""
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.VERSION,
        description="AI Deliberation Engine — Backend API",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    # ── Middleware ──────────────────────────────────────────────────────────────

    # CORS — allow frontend development server
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://localhost:3001",
            "http://127.0.0.1:3000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Rate Limiter middleware (optional, disabled by default)
    if settings.RATE_LIMIT_ENABLED:
        from app.core.security import RateLimiterMiddleware
        app.add_middleware(RateLimiterMiddleware)  # type: ignore[arg-type]
        logger.info(
            "Rate limiter enabled: {} req / {}s by {}",
            settings.RATE_LIMIT_REQUESTS,
            settings.RATE_LIMIT_WINDOW_SECONDS,
            settings.RATE_LIMIT_BY,
        )

    # API Key middleware (optional, disabled by default)
    if settings.API_KEY_ENABLED:
        from app.core.security import APIKeyMiddleware
        app.add_middleware(APIKeyMiddleware)  # type: ignore[arg-type]
        logger.info("API key authentication enabled")

    # ── Exception Handlers ─────────────────────────────────────────────────────

    app.add_exception_handler(ADEError, ade_error_handler)  # type: ignore[arg-type]

    # ── Routers ────────────────────────────────────────────────────────────────

    # REST API
    app.include_router(api_router)

    # WebSocket
    app.add_api_websocket_route(
        "/ws/{session_id}/{client_id}",
        websocket_endpoint,
    )
    app.add_api_websocket_route(
        "/ws/{session_id}",
        websocket_endpoint,
    )

    logger.info("REST API mounted at {}", settings.API_PREFIX)
    logger.info("WebSocket endpoint at /ws/{{session_id}}/{{client_id}}")

    # ── Root endpoint ──────────────────────────────────────────────────────────

    @app.get("/")
    async def root():
        return {
            "app": settings.APP_NAME,
            "version": settings.VERSION,
            "docs": "/docs",
            "health": f"{settings.API_PREFIX}/health",
        }

    return app


# ── Application Instance ────────────────────────────────────────────────────────

app = create_app()

__all__ = ["app"]
