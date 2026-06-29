"""
Session snapshot service for state persistence and replay.

Captures point-in-time snapshots of session state (periodically, per-stage,
and on completion) so that sessions can be replayed, compared, or audited.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4

from loguru import logger

from app.core.config import settings
from app.services.cache.redis_manager import RedisManager


_KEY_SNAPSHOT_INDEX = "session:{sid}:snapshots"
_KEY_SNAPSHOT_DATA = "session:{sid}:snapshot:{ts}"


class SnapshotService:
    """Manages session state snapshots for replay and comparison.

    Usage::

        svc = SnapshotService(redis_manager)
        snapshot_id = await svc.take_snapshot(session_id, state_dict)
        snapshots = await svc.list_snapshots(session_id)
        state = await svc.get_snapshot(session_id, snapshot_id)
    """

    def __init__(self, redis: RedisManager) -> None:
        self._redis = redis
        self._local_snapshots: dict[str, dict[str, Any]] = {}
        """In-memory fallback: f\"{sid}:{ts}\" → snapshot_data."""

    # ── Take snapshots ──────────────────────────────────────────────────

    async def take_snapshot(
        self,
        session_id: str,
        state: dict[str, Any],
        snapshot_type: str = "stage",
        metadata: Optional[dict[str, Any]] = None,
    ) -> str:
        """Capture a point-in-time snapshot of session state.

        Args:
            session_id: Session UUID string.
            state: The full session state dict to snapshot.
            snapshot_type: One of ``"periodic"``, ``"stage"``, ``"complete"``.
            metadata: Optional additional metadata (e.g., stage name).

        Returns:
            Snapshot ID (timestamp-based).
        """
        timestamp = datetime.now(timezone.utc)
        snapshot_id = timestamp.strftime("%Y%m%dT%H%M%S%f")

        snapshot = {
            "snapshot_id": snapshot_id,
            "session_id": session_id,
            "type": snapshot_type,
            "timestamp": timestamp.isoformat(),
            "metadata": metadata or {},
            "state": state,
        }

        # Store data
        data_key = _KEY_SNAPSHOT_DATA.format(sid=session_id, ts=snapshot_id)
        await self._redis.set(
            data_key,
            snapshot,
            ttl=settings.REDIS_SNAPSHOT_TTL,
        )

        # Add to index (sorted set by timestamp)
        index_key = _KEY_SNAPSHOT_INDEX.format(sid=session_id)
        await self._redis.zadd(
            index_key,
            {snapshot_id: timestamp.timestamp()},
        )

        # Trim to max per session
        await self._trim_snapshots(session_id)

        # Local fallback
        cache_key = f"{session_id}:{snapshot_id}"
        self._local_snapshots[cache_key] = snapshot

        logger.debug(
            "Snapshot taken: session={}, type={}, id={}",
            session_id,
            snapshot_type,
            snapshot_id,
        )
        return snapshot_id

    async def take_stage_snapshot(
        self,
        session_id: str,
        stage_name: str,
        state: dict[str, Any],
    ) -> str:
        """Convenience: take a snapshot marking a specific pipeline stage."""
        return await self.take_snapshot(
            session_id,
            state,
            snapshot_type="stage",
            metadata={"stage": stage_name},
        )

    async def take_complete_snapshot(
        self,
        session_id: str,
        state: dict[str, Any],
    ) -> str:
        """Convenience: take a snapshot on deliberation completion."""
        return await self.take_snapshot(
            session_id,
            state,
            snapshot_type="complete",
            metadata={"status": "completed"},
        )

    # ── List snapshots ──────────────────────────────────────────────────

    async def list_snapshots(
        self,
        session_id: str,
        skip: int = 0,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """List snapshot metadata for a session, newest first.

        Returns list of dicts with keys: snapshot_id, type, timestamp, metadata.
        """
        index_key = _KEY_SNAPSHOT_INDEX.format(sid=session_id)
        ids = await self._redis.zrange(
            index_key,
            start=0,
            stop=-1,
            desc=True,
        )

        if not ids:
            # Fallback: scan local cache
            local_ids = [
                k for k in self._local_snapshots
                if k.startswith(f"{session_id}:")
            ]
            local_ids.sort(reverse=True)
            ids = [lid.split(":", 1)[1] for lid in local_ids]

        snapshots = []
        for sid in ids[skip : skip + limit]:
            snapshot = await self._get_snapshot_meta(session_id, sid)
            if snapshot:
                snapshots.append(snapshot)

        return snapshots

    # ── Get single snapshot ─────────────────────────────────────────────

    async def get_snapshot(
        self,
        session_id: str,
        snapshot_id: str,
    ) -> Optional[dict[str, Any]]:
        """Retrieve a full snapshot by ID, including state."""
        data_key = _KEY_SNAPSHOT_DATA.format(sid=session_id, ts=snapshot_id)
        snapshot = await self._redis.get(data_key)

        if snapshot is not None:
            return snapshot

        # Local fallback
        cache_key = f"{session_id}:{snapshot_id}"
        return self._local_snapshots.get(cache_key)

    async def _get_snapshot_meta(
        self,
        session_id: str,
        snapshot_id: str,
    ) -> Optional[dict[str, Any]]:
        """Return lightweight metadata for a snapshot (excludes full state)."""
        full = await self.get_snapshot(session_id, snapshot_id)
        if full is None:
            return None

        return {
            "snapshot_id": full["snapshot_id"],
            "type": full["type"],
            "timestamp": full["timestamp"],
            "metadata": full.get("metadata", {}),
        }

    # ── Delete ──────────────────────────────────────────────────────────

    async def delete_snapshot(
        self,
        session_id: str,
        snapshot_id: str,
    ) -> bool:
        """Delete a single snapshot."""
        data_key = _KEY_SNAPSHOT_DATA.format(sid=session_id, ts=snapshot_id)
        await self._redis.delete(data_key)

        index_key = _KEY_SNAPSHOT_INDEX.format(sid=session_id)
        await self._redis.zrem(index_key, snapshot_id)

        cache_key = f"{session_id}:{snapshot_id}"
        self._local_snapshots.pop(cache_key, None)

        return True

    async def delete_all_snapshots(self, session_id: str) -> int:
        """Delete all snapshots for a session. Returns count deleted."""
        snapshots = await self.list_snapshots(session_id, limit=settings.SNAPSHOT_MAX_PER_SESSION)
        for snap in snapshots:
            await self.delete_snapshot(session_id, snap["snapshot_id"])

        # Clean index
        index_key = _KEY_SNAPSHOT_INDEX.format(sid=session_id)
        await self._redis.delete(index_key)

        return len(snapshots)

    # ── Internal ────────────────────────────────────────────────────────

    async def _trim_snapshots(self, session_id: str) -> None:
        """Remove oldest snapshots if count exceeds max."""
        snapshots = await self.list_snapshots(session_id, limit=settings.SNAPSHOT_MAX_PER_SESSION + 1)
        if len(snapshots) <= settings.SNAPSHOT_MAX_PER_SESSION:
            return

        # Remove excess (oldest ones)
        to_remove = snapshots[settings.SNAPSHOT_MAX_PER_SESSION:]
        for snap in to_remove:
            await self.delete_snapshot(session_id, snap["snapshot_id"])
