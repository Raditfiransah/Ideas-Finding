"""
API router aggregation.

Combines all sub-routers (health, sessions, agents, ideas, history, config)
under a single ``api_router`` mounted at ``/api/v1``.
"""

from fastapi import APIRouter

from app.api.routers.agents import router as agents_router
from app.api.routers.config import router as config_router
from app.api.routers.health import router as health_router
from app.api.routers.history import router as history_router
from app.api.routers.ideas import router as ideas_router
from app.api.routers.memories import router as memories_router
from app.api.routers.sessions import router as sessions_router

api_router = APIRouter(prefix="/api/v1")

# Health endpoints (no prefix — mounted at /api/v1/health)
api_router.include_router(health_router)

# Sessions CRUD (prefix /sessions — mounted at /api/v1/sessions)
api_router.include_router(sessions_router)

# Agent configuration (prefix /agents — mounted at /api/v1/agents)
api_router.include_router(agents_router)

# Ideas nested under sessions (mounted at /api/v1/sessions/{session_id}/ideas)
api_router.include_router(
    ideas_router,
    prefix="/sessions/{session_id}/ideas",
)

# Memories nested under sessions (mounted at /api/v1/sessions/{session_id}/memories)
api_router.include_router(memories_router)

# History (prefix /history — mounted at /api/v1/history)
api_router.include_router(history_router)

# System config (prefix /config — mounted at /api/v1/config)
api_router.include_router(config_router)


__all__ = ["api_router"]
