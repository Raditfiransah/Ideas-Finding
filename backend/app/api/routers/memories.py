"""
Memories REST API endpoints.

Provides CRUD operations for long-term memory entries, semantic search,
session context building, and memory consolidation.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from loguru import logger

from app.core.deps import get_memory_service, get_session_store
from app.models.memory import MemoryEntry, MemoryType
from app.services.cache.session_store import SessionStore
from app.services.memory.memory_consolidator import MemoryConsolidator
from app.services.memory.memory_service import MemoryService

router = APIRouter(prefix="/sessions/{session_id}/memories", tags=["Memories"])


@router.get("", response_model=list[MemoryEntry])
async def list_memories(
    session_id: str,
    limit: int = Query(50, ge=1, le=200, description="Max entries to return"),
    memory_service: MemoryService = Depends(get_memory_service),
    session_store: SessionStore = Depends(get_session_store),
):
    """List all memory entries for a session."""
    session = await session_store.get(session_id)
    if not session:
        raise HTTPException(
            status_code=404,
            detail=f"Session {session_id} not found",
        )

    entries = await memory_service.list_by_session(session_id, limit=limit)
    logger.debug("Listed {} memories for session {}", len(entries), session_id)
    return entries


@router.post("", response_model=MemoryEntry, status_code=201)
async def create_memory(
    session_id: str,
    payload: MemoryEntry,
    memory_service: MemoryService = Depends(get_memory_service),
    session_store: SessionStore = Depends(get_session_store),
):
    """Create a new memory entry for a session.

    The entry's ``session_id`` is overridden to match the URL parameter.
    """
    session = await session_store.get(session_id)
    if not session:
        raise HTTPException(
            status_code=404,
            detail=f"Session {session_id} not found",
        )

    # Import UUID here to avoid circular / top-level issues
    from uuid import UUID

    # Override session_id from payload
    payload.session_id = UUID(session_id)

    stored = await memory_service.store(payload)
    logger.info("Memory created: id={}, session={}", stored.id, session_id)
    return stored


@router.get("/search", response_model=list[MemoryEntry])
async def search_memories(
    session_id: str,
    q: str = Query(..., min_length=1, description="Search query"),
    type_filter: Optional[str] = Query(
        None,
        description="Optional memory type filter (session, knowledge, long_term, vector)",
    ),
    limit: int = Query(10, ge=1, le=50, description="Max results"),
    memory_service: MemoryService = Depends(get_memory_service),
):
    """Semantic search across memories for a session."""
    mem_type = None
    if type_filter:
        try:
            mem_type = MemoryType(type_filter)
        except ValueError:
            valid = [t.value for t in MemoryType]
            raise HTTPException(
                status_code=422,
                detail=f"Invalid memory type: {type_filter!r}. Valid: {valid}",
            )

    results = await memory_service.search(q, type_filter=mem_type, limit=limit)
    logger.debug(
        "Memory search: query={!r}, session={}, results={}",
        q,
        session_id,
        len(results),
    )
    return results


@router.post("/consolidate", response_model=Optional[MemoryEntry])
async def consolidate_session_memories(
    session_id: str,
    memory_service: MemoryService = Depends(get_memory_service),
    session_store: SessionStore = Depends(get_session_store),
):
    """Trigger memory consolidation for a session.

    Gathers all session memories, compresses them via LLM, and stores
    the result as a long-term memory entry.
    """
    session = await session_store.get(session_id)
    if not session:
        raise HTTPException(
            status_code=404,
            detail=f"Session {session_id} not found",
        )

    consolidator = MemoryConsolidator(memory_service)
    entry = await consolidator.consolidate_session(session_id)

    if entry is None:
        # Not enough memories to consolidate
        return None

    logger.info(
        "Session memories consolidated: session={}, memory={}",
        session_id,
        entry.id,
    )
    return entry


@router.get("/context", response_model=str)
async def get_session_context(
    session_id: str,
    q: str = Query(
        ...,
        min_length=1,
        description="Query to find relevant context",
    ),
    max_memories: int = Query(
        5,
        ge=1,
        le=20,
        description="Maximum memories to include",
    ),
    memory_service: MemoryService = Depends(get_memory_service),
):
    """Build a context string from relevant memories for the given query."""
    context = await memory_service.get_context_for_session(
        session_id,
        q,
        max_memories=max_memories,
    )
    return context


@router.get("/{memory_id}", response_model=MemoryEntry)
async def get_memory(
    session_id: str,
    memory_id: str,
    memory_service: MemoryService = Depends(get_memory_service),
):
    """Retrieve a single memory entry by ID."""
    entry = await memory_service.get(memory_id)
    if entry is None:
        raise HTTPException(
            status_code=404,
            detail=f"Memory {memory_id} not found",
        )
    return entry


@router.delete("/{memory_id}", status_code=204)
async def delete_memory(
    session_id: str,
    memory_id: str,
    memory_service: MemoryService = Depends(get_memory_service),
):
    """Delete a memory entry."""
    deleted = await memory_service.delete(memory_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail=f"Memory {memory_id} not found",
        )
    logger.info("Memory deleted: id={}", memory_id)
