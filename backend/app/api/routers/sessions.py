"""
Sessions CRUD endpoints.

Manages the full lifecycle of a deliberation session: create, read, update,
delete, and state transitions (start, pause, resume, cancel).

Uses SessionStore as the backend storage (Redis + in-memory fallback),
replacing the original in-memory dictionaries.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from loguru import logger

from app.core.deps import get_diff_service, get_memory_service, get_session_store, get_snapshot_service
from app.models.session import SessionCreate, SessionResponse, SessionStatus
from app.services.cache.session_store import SessionStore
from app.services.history.diff_service import DiffService
from app.services.history.snapshot_service import SnapshotService
from app.services.memory.memory_service import MemoryService

# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

router = APIRouter(prefix="/sessions", tags=["Sessions"])


# ── Helpers ──────────────────────────────────────────────────────────────


async def _get_session_or_404(session_id: str, store: SessionStore) -> dict[str, Any]:
    """Return a session dict or raise ``HTTPException(404)``."""
    session = await store.get(session_id)
    if session is None:
        raise HTTPException(
            status_code=404,
            detail=f"Session {session_id} not found",
        )
    return session


async def _record_event(
    store: SessionStore,
    session_id: str,
    event_type: str,
    payload: dict[str, Any] | None = None,
) -> None:
    """Append a timeline event via ``SessionStore.add_event``."""
    await store.add_event(session_id, event_type, payload or {})


def _session_to_response(data: dict[str, Any]) -> SessionResponse:
    """Convert an internal session dict to a validated ``SessionResponse``."""
    # Ensure id is a UUID (Pydantic v2 accepts string→UUID implicitly,
    # but we are explicit for safety)
    if isinstance(data.get("id"), str):
        data = {**data, "id": UUID(data["id"])}
    return SessionResponse(**data)


# ---------------------------------------------------------------------------
# CRUD endpoints
# ---------------------------------------------------------------------------


@router.post("", response_model=SessionResponse, status_code=201)
async def create_session(
    payload: SessionCreate,
    background_tasks: BackgroundTasks,
    store: SessionStore = Depends(get_session_store),
):
    """Create a new deliberation session.

    The session is initialised with ``PENDING`` status and persisted via
    the ``SessionStore``.
    """
    session_id = str(uuid4())
    now = datetime.now(timezone.utc)

    session_data: dict[str, Any] = {
        "id": session_id,
        "status": SessionStatus.PENDING.value,
        "user_prompt": payload.user_prompt,
        "iteration_count": 0,
        "max_iterations": payload.config_overrides.get("max_iterations", 3) if payload.config_overrides else 3,
        "agent_ids": payload.config_overrides.get("agent_ids", []) if payload.config_overrides else [],
        "created_at": now.isoformat(),
        "updated_at": now.isoformat(),
        "completed_at": None,
    }

    await store.create(session_data)
    await _record_event(store, session_id, "session.created", {"user_prompt": payload.user_prompt})

    logger.info("Session created: id={}", session_id)
    return _session_to_response(session_data)


@router.get("", response_model=list[SessionResponse])
async def list_sessions(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records to return"),
    store: SessionStore = Depends(get_session_store),
):
    """List all sessions with pagination support.

    Sessions are returned newest-first via the ``SessionStore``.
    """
    all_sessions = await store.list(skip=skip, limit=limit)
    logger.debug("Listed {} sessions (skip={}, limit={})", len(all_sessions), skip, limit)
    return [_session_to_response(s) for s in all_sessions]


@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(
    session_id: UUID,
    store: SessionStore = Depends(get_session_store),
):
    """Retrieve a single session by its UUID."""
    data = await _get_session_or_404(str(session_id), store)
    logger.debug("Retrieved session: id={}", session_id)
    return _session_to_response(data)


@router.patch("/{session_id}", response_model=SessionResponse)
async def update_session(
    session_id: UUID,
    payload: dict[str, Any],
    store: SessionStore = Depends(get_session_store),
):
    """Partially update a session (e.g. pause, cancel, or change config).

    Accepts any JSON object; recognised keys are merged into the stored
    session data.  Use the dedicated ``/start``, ``/pause``, ``/resume``,
    ``/cancel`` endpoints for state transitions.
    """
    sid = str(session_id)
    data = await _get_session_or_404(sid, store)

    # Protect immutable fields
    payload.pop("id", None)
    payload.pop("created_at", None)

    # SessionStore.update merges payload and persists
    updated = await store.update(sid, payload)
    await _record_event(store, sid, "session.updated", payload)
    logger.info("Session updated: id={}, fields={}", sid, set(payload.keys()))
    return _session_to_response(updated)


@router.delete("/{session_id}", status_code=204)
async def delete_session(
    session_id: UUID,
    store: SessionStore = Depends(get_session_store),
):
    """Delete a session and all related data (ideas, events, etc.)."""
    sid = str(session_id)
    await _get_session_or_404(sid, store)  # ensure it exists

    await store.delete(sid)
    logger.info("Session deleted: id={}", sid)
    # 204 No Content — no response body


# ---------------------------------------------------------------------------
# Background deliberation runner
# ---------------------------------------------------------------------------


async def _run_deliberation(
    session_id: str,
    store: SessionStore,
    snapshot_service: SnapshotService,
    memory_service: MemoryService,
) -> None:
    """Background task yang menjalankan deliberation pipeline.

    Menggunakan ``DeliberationRunner`` untuk mengeksekusi LangGraph pipeline
    lengkap, menyimpan hasil ideas via ``SessionStore.save_ideas``, dan
    memperbarui status session.  Setelah selesai, snapshot dan long-term
    memory disimpan.
    """
    logger.info("Deliberation started for session: id={}", session_id)
    try:
        data = await _get_session_or_404(session_id, store)
        await store.update(session_id, {"status": SessionStatus.UNDERSTANDING.value})
        await _record_event(store, session_id, "session.status_changed", {"status": SessionStatus.UNDERSTANDING.value})

        # ── Run the LangGraph deliberation pipeline ────────────────────
        from uuid import UUID as _UUID
        from app.services.orchestrator import DeliberationRunner

        runner = DeliberationRunner(
            session_id=_UUID(session_id),
            config={"max_iterations": data.get("max_iterations", 3)},
        )
        final_output = await runner.run(user_prompt=data.get("user_prompt", ""))

        # ── Recover final state via runner's graph ────────────────────
        # Re-run synchronously to get the full state (run() only returns final_output)
        from app.services.orchestrator.graph import DeliberationState, build_deliberation_graph

        graph = build_deliberation_graph()
        initial_state: DeliberationState = {
            "session_id": _UUID(session_id),
            "user_prompt": data.get("user_prompt", ""),
            "iteration_count": 0,
            "max_iterations": data.get("max_iterations", 3),
            "problem_understanding": None,
            "task_decomposition": None,
            "ideas": [],
            "normalized_ideas": [],
            "duplicates": [],
            "clusters": [],
            "rankings": [],
            "cross_reviews": [],
            "reflection_result": None,
            "fusions": [],
            "candidates": [],
            "judgment": None,
            "final_output": None,
            "current_stage": "pending",
            "error": None,
            "status": "running",
            "events": [],
        }
        final_state = await graph.ainvoke(initial_state)

        # ── Save ideas via SessionStore ────────────────────────────────
        ideas = final_state.get("normalized_ideas", []) or final_state.get("ideas", [])
        session_ideas: dict[str, dict[str, Any]] = {}

        if ideas:
            def _normalize_evidence(ev: Any) -> dict:
                """Convert string evidence to dict format."""
                if isinstance(ev, dict):
                    return ev
                if isinstance(ev, str):
                    return {"content": ev, "source": None, "confidence": 1.0,
                            "created_at": datetime.now(timezone.utc).isoformat()}
                return {"content": str(ev), "source": None, "confidence": 1.0,
                        "created_at": datetime.now(timezone.utc).isoformat()}

            def _normalize_risk(r: Any) -> dict:
                if isinstance(r, dict):
                    return r
                return {"description": str(r), "severity": 0.5, "likelihood": 0.5}

            for idea in ideas:
                idea_id = str(uuid4())
                evidence_raw = idea.get("evidence", []) or []
                risks_raw = idea.get("risks", []) or []
                session_ideas[idea_id] = {
                    "id": idea_id,
                    "content": idea.get("summary") or idea.get("title") or "",
                    "status": "active",
                    "agent_id": idea.get("agent_type", "unknown"),
                    "session_id": session_id,
                    "parent_id": None,
                    "evidence": [_normalize_evidence(e) for e in evidence_raw],
                    "risks": [_normalize_risk(r) for r in risks_raw],
                    "score": idea.get("confidence", 0.0) or 0.0,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                }

            await store.save_ideas(session_id, session_ideas)
            logger.info("Saved {} ideas for session {}", len(session_ideas), session_id)

        # ── Update session with final state ───────────────────────────
        stages = {
            "problem_understanding": {"status": "completed"},
            "task_decomposition": {"status": "completed"},
            "idea_generation": {"status": "completed"},
            "normalization": {"status": "completed"},
            "duplicate_detection": {"status": "completed"},
            "clustering": {"status": "completed"},
            "ranking": {"status": "completed"},
            "cross_review": {"status": "completed"},
            "reflection": {"status": "completed"},
            "fusion": {"status": "completed"},
            "consensus": {"status": "completed"},
            "judging": {"status": "completed"},
            "completed": {"status": "completed"},
        }

        updates: dict[str, Any] = {
            "status": SessionStatus.COMPLETED.value,
            "iteration_count": final_state.get("iteration_count", 3),
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "final_output": final_output if final_output else final_state.get("final_output"),
            "stages": stages,
        }
        await store.update(session_id, updates)
        await _record_event(store, session_id, "session.status_changed", {"status": SessionStatus.COMPLETED.value})

        # ── Take snapshot ─────────────────────────────────────────────
        try:
            await snapshot_service.take_complete_snapshot(session_id, final_state)
            logger.debug("Complete snapshot taken for session: id={}", session_id)
        except Exception as snap_err:
            logger.warning("Failed to take snapshot for session {}: {}", session_id, snap_err)

        # ── Store results in long-term memory ─────────────────────────
        try:
            # Pass raw ideas from the graph (memory_service expects
            # keys like ``agent_type``, ``summary`` / ``title``)
            ideas_for_memory = ideas if ideas else list(session_ideas.values())
            final_output_dict: dict[str, Any] | None = (
                {"summary": final_output} if final_output else None
            )
            memories_count = await memory_service.store_session_results(
                session_id,
                ideas=ideas_for_memory,
                final_output=final_output_dict,
            )
            logger.info("Stored {} memories from session results", memories_count)
        except Exception as mem_err:
            logger.warning("Failed to store memories for session {}: {}", session_id, mem_err)

        logger.info("Deliberation completed for session: id={}", session_id)

    except Exception:
        logger.exception("Deliberation failed for session: id={}", session_id)
        try:
            await store.update(session_id, {"status": SessionStatus.FAILED.value})
            await _record_event(store, session_id, "session.status_changed", {"status": SessionStatus.FAILED.value})
        except Exception:
            pass


# ---------------------------------------------------------------------------
# State-transition endpoints
# ---------------------------------------------------------------------------


@router.post("/{session_id}/start", response_model=SessionResponse)
async def start_session(
    session_id: UUID,
    background_tasks: BackgroundTasks,
    store: SessionStore = Depends(get_session_store),
    snapshot_service: SnapshotService = Depends(get_snapshot_service),
    memory_service: MemoryService = Depends(get_memory_service),
):
    """Start the deliberation pipeline for a session.

    The session must be in ``PENDING`` or ``FAILED`` status.  The actual
    deliberation runs as a background task.
    """
    sid = str(session_id)
    data = await _get_session_or_404(sid, store)
    current = data["status"]

    if isinstance(current, SessionStatus):
        current_val = current.value
    else:
        current_val = str(current)

    if current_val not in (SessionStatus.PENDING.value, SessionStatus.FAILED.value):
        raise HTTPException(
            status_code=409,
            detail=f"Cannot start session in status {current_val!r}. "
            f"Expected PENDING or FAILED.",
        )

    await store.update(sid, {"status": SessionStatus.UNDERSTANDING.value})
    await _record_event(store, sid, "session.started", {})

    background_tasks.add_task(_run_deliberation, sid, store, snapshot_service, memory_service)
    logger.info("Session start triggered: id={}", sid)

    # Reload to return fresh state
    updated = await _get_session_or_404(sid, store)
    return _session_to_response(updated)


@router.post("/{session_id}/pause", response_model=SessionResponse)
async def pause_session(
    session_id: UUID,
    store: SessionStore = Depends(get_session_store),
):
    """Pause a running session.

    Only sessions in ``UNDERSTANDING``, ``GENERATING``, or similar
    in-progress states can be paused.
    """
    sid = str(session_id)
    data = await _get_session_or_404(sid, store)
    current = data["status"]

    if isinstance(current, SessionStatus):
        current_val = current.value
    else:
        current_val = str(current)

    if current_val in (
        SessionStatus.PENDING.value,
        SessionStatus.COMPLETED.value,
        SessionStatus.FAILED.value,
    ):
        raise HTTPException(
            status_code=409,
            detail=f"Cannot pause session in status {current_val!r}.",
        )

    await store.update(sid, {"status": SessionStatus.PAUSED.value})
    await _record_event(store, sid, "session.paused", {})
    logger.info("Session paused: id={}", sid)

    updated = await _get_session_or_404(sid, store)
    return _session_to_response(updated)


@router.post("/{session_id}/resume", response_model=SessionResponse)
async def resume_session(
    session_id: UUID,
    store: SessionStore = Depends(get_session_store),
):
    """Resume a paused session."""
    sid = str(session_id)
    data = await _get_session_or_404(sid, store)
    current = data["status"]

    if isinstance(current, SessionStatus):
        current_val = current.value
    else:
        current_val = str(current)

    if current_val != SessionStatus.PAUSED.value:
        raise HTTPException(
            status_code=409,
            detail=f"Cannot resume session in status {current_val!r}. Expected paused.",
        )

    await store.update(sid, {"status": SessionStatus.UNDERSTANDING.value})
    await _record_event(store, sid, "session.resumed", {})
    logger.info("Session resumed: id={}", sid)

    updated = await _get_session_or_404(sid, store)
    return _session_to_response(updated)


@router.post("/{session_id}/cancel", response_model=SessionResponse)
async def cancel_session(
    session_id: UUID,
    store: SessionStore = Depends(get_session_store),
):
    """Cancel a session regardless of its current state.

    Cancelled sessions are marked as ``FAILED`` with a cancelled flag.
    """
    sid = str(session_id)
    data = await _get_session_or_404(sid, store)

    await store.update(sid, {
        "status": SessionStatus.FAILED.value,
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "cancelled": True,
    })
    await _record_event(store, sid, "session.cancelled", {})
    logger.info("Session cancelled: id={}", sid)

    updated = await _get_session_or_404(sid, store)
    return _session_to_response(updated)


# ---------------------------------------------------------------------------
# Snapshot / Replay / Compare endpoints
# ---------------------------------------------------------------------------


@router.get("/{session_id}/snapshots")
async def list_session_snapshots(
    session_id: UUID,
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records to return"),
    snapshot_service: SnapshotService = Depends(get_snapshot_service),
):
    """List all snapshots for a session (metadata only, newest first)."""
    sid = str(session_id)
    snapshots = await snapshot_service.list_snapshots(sid, skip=skip, limit=limit)
    logger.debug("Listed {} snapshots for session {}", len(snapshots), sid)
    return snapshots


@router.get("/{session_id}/snapshots/{snapshot_id}")
async def get_session_snapshot(
    session_id: UUID,
    snapshot_id: str,
    snapshot_service: SnapshotService = Depends(get_snapshot_service),
):
    """Get a specific snapshot with full state."""
    sid = str(session_id)
    snapshot = await snapshot_service.get_snapshot(sid, snapshot_id)
    if snapshot is None:
        raise HTTPException(
            status_code=404,
            detail=f"Snapshot {snapshot_id} not found for session {sid}",
        )
    return snapshot


@router.post("/{session_id}/replay")
async def replay_session(
    session_id: UUID,
    snapshot_service: SnapshotService = Depends(get_snapshot_service),
):
    """Replay session by returning snapshot states in chronological order.

    Useful for animating or stepping through the deliberation process.
    """
    sid = str(session_id)
    snapshots = await snapshot_service.list_snapshots(sid, limit=1000)

    # Return snapshots in chronological order (oldest first)
    snapshots.reverse()

    # Attach full state to each snapshot
    result = []
    for snap in snapshots:
        full = await snapshot_service.get_snapshot(sid, snap["snapshot_id"])
        if full:
            result.append(full)

    return {
        "session_id": sid,
        "snapshot_count": len(result),
        "snapshots": result,
    }


@router.post("/{session_id}/compare")
async def compare_session(
    session_id: UUID,
    snapshot_service: SnapshotService = Depends(get_snapshot_service),
    diff_service: DiffService = Depends(get_diff_service),
):
    """Compare this session's snapshots sequentially.

    Returns a list of diffs between consecutive snapshots, showing how
    ideas, status, and stages evolved over time.
    """
    sid = str(session_id)
    snapshots = await snapshot_service.list_snapshots(sid, limit=1000)

    if len(snapshots) < 2:
        raise HTTPException(
            status_code=400,
            detail=f"Need at least 2 snapshots to compare (found {len(snapshots)}).",
        )

    comparisons = []
    for i in range(len(snapshots) - 1):
        a = await snapshot_service.get_snapshot(sid, snapshots[i]["snapshot_id"])
        b = await snapshot_service.get_snapshot(sid, snapshots[i + 1]["snapshot_id"])
        if a and b:
            diff = await diff_service.compare_snapshots(a, b)
            comparisons.append({
                "from_snapshot": snapshots[i]["snapshot_id"],
                "to_snapshot": snapshots[i + 1]["snapshot_id"],
                "diff": diff,
            })

    return {
        "session_id": sid,
        "snapshot_count": len(snapshots),
        "comparisons": comparisons,
    }
