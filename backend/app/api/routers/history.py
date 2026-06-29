"""
History & replay endpoints.

Provides read-only access to completed sessions and their event timelines
for post-hoc analysis, replay, and auditing.  Uses ``SessionStore`` for
persistence with automatic Redis/in-memory fallback.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from loguru import logger

from app.core.deps import get_session_store, get_snapshot_service
from app.models.session import SessionResponse, SessionStatus
from app.services.cache.session_store import SessionStore
from app.services.history.snapshot_service import SnapshotService
from app.services.history.diff_service import DiffService

# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

router = APIRouter(prefix="/history", tags=["History"])


def _session_to_response(data: dict[str, Any]) -> SessionResponse:
    """Convert an internal session dict to a validated ``SessionResponse``."""
    return SessionResponse(**data)


@router.get("", response_model=list[SessionResponse])
async def list_completed_sessions(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records to return"),
    store: SessionStore = Depends(get_session_store),
):
    """List all completed sessions (COMPLETED or FAILED status)."""
    all_sessions = await store.list(skip=0, limit=200)
    completed: list[dict[str, Any]] = [
        s
        for s in all_sessions
        if s.get("status") in (SessionStatus.COMPLETED.value, SessionStatus.FAILED.value)
    ]
    # Sort by completed_at descending (newest first)
    completed.sort(
        key=lambda s: s.get("completed_at") or s.get("created_at", datetime.min),
        reverse=True,
    )
    page = completed[skip : skip + limit]
    logger.debug("Listed {} completed sessions (skip={}, limit={})", len(page), skip, limit)
    return [_session_to_response(s) for s in page]


@router.get("/{session_id}", response_model=dict[str, Any])
async def get_session_replay(
    session_id: UUID,
    store: SessionStore = Depends(get_session_store),
):
    """Get full replay data for a completed session.

    Returns the session metadata together with its full event timeline
    and all associated ideas.
    """
    sid = str(session_id)
    session_data = await store.get(sid)
    if session_data is None:
        raise HTTPException(status_code=404, detail=f"Session {sid} not found")

    events = await store.get_events(sid)

    # Collect ideas for this session
    session_ideas = await store.get_ideas(sid)
    ideas_list = list(session_ideas.values())

    replay = {
        "session": _session_to_response(session_data).model_dump(mode="json"),
        "events": events,
        "ideas": ideas_list,
    }
    logger.debug("Built replay data for session: id={}, events={}, ideas={}", sid, len(events), len(ideas_list))
    return replay


@router.get("/{session_id}/timeline", response_model=list[dict[str, Any]])
async def get_session_timeline(
    session_id: UUID,
    store: SessionStore = Depends(get_session_store),
):
    """Get the chronological event timeline for a session.

    Each event contains ``event_type``, ``timestamp``, and an optional
    ``payload`` dict.
    """
    sid = str(session_id)
    session_data = await store.get(sid)
    if session_data is None:
        raise HTTPException(status_code=404, detail=f"Session {sid} not found")

    events = await store.get_events(sid)
    logger.debug("Retrieved timeline for session: id={}, events={}", sid, len(events))
    return events


@router.get("/{session_id}/snapshots", response_model=list[dict[str, Any]])
async def list_session_snapshots(
    session_id: UUID,
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records to return"),
    store: SessionStore = Depends(get_session_store),
    snapshot_service: SnapshotService = Depends(get_snapshot_service),
):
    """List all snapshots for a session."""
    sid = str(session_id)
    session_data = await store.get(sid)
    if session_data is None:
        raise HTTPException(status_code=404, detail=f"Session {sid} not found")

    snapshots = await snapshot_service.list_snapshots(sid, skip=skip, limit=limit)
    return snapshots


@router.get("/{session_id}/snapshots/{snapshot_id}", response_model=dict[str, Any])
async def get_session_snapshot(
    session_id: UUID,
    snapshot_id: str,
    snapshot_service: SnapshotService = Depends(get_snapshot_service),
):
    """Get a specific snapshot with full state data."""
    snapshot = await snapshot_service.get_snapshot(str(session_id), snapshot_id)
    if snapshot is None:
        raise HTTPException(
            status_code=404,
            detail=f"Snapshot {snapshot_id} not found for session {session_id}",
        )
    return snapshot


@router.post("/{session_id}/replay", response_model=list[dict[str, Any]])
async def replay_session(
    session_id: UUID,
    snapshot_service: SnapshotService = Depends(get_snapshot_service),
):
    """Replay a session by returning all snapshots in chronological order.

    Returns a list of snapshot states that can be stepped through
    to visualise the deliberation process.
    """
    snapshots = await snapshot_service.list_snapshots(str(session_id), limit=100)
    # Return oldest-first for replay
    snapshots.reverse()

    result = []
    for snap_meta in snapshots:
        full = await snapshot_service.get_snapshot(
            str(session_id), snap_meta["snapshot_id"]
        )
        if full:
            result.append(full)

    return result


@router.post("/{session_id}/compare", response_model=list[dict[str, Any]])
async def compare_session_snapshots(
    session_id: UUID,
    snapshot_service: SnapshotService = Depends(get_snapshot_service),
):
    """Compare consecutive snapshots and return the diffs.

    Returns a list of diff results between each pair of consecutive
    snapshots.
    """
    snapshots = await snapshot_service.list_snapshots(str(session_id), limit=100)
    if len(snapshots) < 2:
        return []

    # Oldest first
    snapshots.reverse()
    diff_service = DiffService()
    results = []

    for i in range(len(snapshots) - 1):
        snap_a = await snapshot_service.get_snapshot(
            str(session_id), snapshots[i]["snapshot_id"]
        )
        snap_b = await snapshot_service.get_snapshot(
            str(session_id), snapshots[i + 1]["snapshot_id"]
        )
        if snap_a and snap_b:
            diff = await diff_service.compare_snapshots(snap_a, snap_b)
            diff["snapshot_a"] = snapshots[i]["snapshot_id"]
            diff["snapshot_b"] = snapshots[i + 1]["snapshot_id"]
            results.append(diff)

    return results
