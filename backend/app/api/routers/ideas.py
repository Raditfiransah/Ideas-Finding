"""
Ideas endpoints — nested under sessions.

Provides CRUD and search operations for ideas generated during a
deliberation session.  Uses ``SessionStore`` for persistence with
automatic Redis/in-memory fallback.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from loguru import logger

from app.core.deps import get_session_store
from app.models.idea import IdeaResponse
from app.services.cache.session_store import SessionStore

# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

router = APIRouter(tags=["Ideas"])


async def _get_session_ideas(
    session_id: str,
    store: SessionStore,
) -> dict[str, Any]:
    """Return the ideas dict for a session from the store."""
    ideas = await store.get_ideas(session_id)
    return ideas or {}


async def _get_idea_or_404(
    session_id: str,
    idea_id: str,
    store: SessionStore,
) -> dict[str, Any]:
    """Return an idea dict or raise ``HTTPException(404)``."""
    session_ideas = await _get_session_ideas(session_id, store)
    idea = session_ideas.get(idea_id)
    if idea is None:
        raise HTTPException(
            status_code=404,
            detail=f"Idea {idea_id} not found in session {session_id}",
        )
    return idea


def _idea_to_response(data: dict[str, Any]) -> IdeaResponse:
    """Convert an internal idea dict to a validated ``IdeaResponse``."""
    return IdeaResponse(**data)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("", response_model=list[IdeaResponse])
async def list_ideas(
    session_id: UUID,
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records to return"),
    store: SessionStore = Depends(get_session_store),
):
    """List all ideas in a session with pagination."""
    sid = str(session_id)
    session_ideas = await _get_session_ideas(sid, store)
    all_ideas: list[dict[str, Any]] = list(session_ideas.values())
    # Sort by created_at descending (newest first)
    all_ideas.sort(key=lambda i: i.get("created_at", datetime.min), reverse=True)
    page = all_ideas[skip : skip + limit]
    logger.debug("Listed {} ideas for session {} (skip={}, limit={})", len(page), sid, skip, limit)
    return [_idea_to_response(i) for i in page]


@router.get("/search", response_model=list[IdeaResponse])
async def search_ideas(
    session_id: UUID,
    agent: Optional[str] = Query(None, description="Filter by originating agent ID"),
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0, description="Minimum confidence score"),
    category: Optional[str] = Query(None, description="Filter by category/tag"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records to return"),
    store: SessionStore = Depends(get_session_store),
):
    """Search ideas within a session with optional filters.

    Supports filtering by:
    - **agent**: originating agent identifier (e.g. ``analyst``)
    - **min_confidence**: minimum confidence threshold (0.0 – 1.0)
    - **category**: metadata category tag
    """
    sid = str(session_id)
    session_ideas = await _get_session_ideas(sid, store)

    results: list[dict[str, Any]] = []
    for idea in session_ideas.values():
        if agent is not None and idea.get("agent_id") != agent:
            continue
        if min_confidence is not None and idea.get("score", 0.0) < min_confidence:
            continue
        if category is not None:
            idea_cats = idea.get("metadata", {}).get("categories", []) if isinstance(idea.get("metadata"), dict) else []
            if category not in idea_cats:
                continue
        results.append(idea)

    # Sort by score descending
    results.sort(key=lambda i: i.get("score", 0.0), reverse=True)
    page = results[skip : skip + limit]
    logger.debug(
        "Searched ideas for session {} (agent={}, min_confidence={}, category={}): {} results",
        sid, agent, min_confidence, category, len(page),
    )
    return [_idea_to_response(i) for i in page]


@router.get("/{idea_id}", response_model=IdeaResponse)
async def get_idea(
    session_id: UUID,
    idea_id: UUID,
    store: SessionStore = Depends(get_session_store),
):
    """Retrieve a single idea by its UUID within a session."""
    data = await _get_idea_or_404(str(session_id), str(idea_id), store)
    logger.debug("Retrieved idea: id={} in session={}", idea_id, session_id)
    return _idea_to_response(data)



