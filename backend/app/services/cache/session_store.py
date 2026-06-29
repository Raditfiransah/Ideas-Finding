"""
Redis-backed session store with in-memory fallback.

Replaces the original in-memory ``sessions_db`` and ``session_events_db``
global dicts with a persistent store that transparently falls back to local
dictionaries when Redis is unavailable.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4

from loguru import logger

from app.core.config import settings
from app.services.cache.redis_manager import RedisManager


# Key patterns
_KEY_SESSION = "session:{sid}"
_KEY_SESSION_EVENTS = "session:{sid}:events"
_KEY_SESSION_INDEX = "session:index"
_KEY_SESSION_IDEAS = "session:{sid}:ideas"


class SessionStore:
    """Persistent session store backed by Redis with automatic fallback.

    Usage::

        store = SessionStore(redis_manager)
        await store.create(session_data)
        data = await store.get(session_id)
        await store.update(session_id, {"status": "completed"})
    """

    def __init__(self, redis: RedisManager) -> None:
        self._redis = redis
        self._local_cache: dict[str, dict[str, Any]] = {}
        """In-memory fallback: session_id → session_data."""
        self._local_events: dict[str, list[dict[str, Any]]] = {}
        """In-memory fallback: session_id → list of events."""

    # ── CRUD operations ──────────────────────────────────────────────────

    async def create(
        self,
        session_data: dict[str, Any],
        ttl: Optional[int] = None,
    ) -> str:
        """Create a new session entry.

        Auto-generates an ID if not provided.

        Args:
            session_data: Session data dict.
            ttl: Optional TTL in seconds (defaults to ``REDIS_SESSION_TTL``).

        Returns:
            The session ID (string).
        """
        session_id = session_data.get("id")
        if not session_id:
            session_id = str(uuid4())
            session_data["id"] = session_id
        elif not isinstance(session_id, str):
            session_id = str(session_id)
            session_data["id"] = session_id

        ttl = ttl or settings.REDIS_SESSION_TTL

        # Store in Redis
        await self._redis.set(_KEY_SESSION.format(sid=session_id), session_data, ttl=ttl)

        # Add to sorted set index (for listing)
        created_at = session_data.get("created_at", datetime.now(timezone.utc))
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        score = created_at.timestamp()
        await self._redis.zadd(_KEY_SESSION_INDEX, {session_id: float(score)})

        # Local cache fallback
        self._local_cache[session_id] = dict(session_data)

        logger.debug("SessionStore created: id={}", session_id)

        # Increment metrics
        try:
            from app.core.metrics import ade_sessions_created_total
            ade_sessions_created_total.inc()
        except Exception:
            pass

        return session_id

    async def get(self, session_id: str) -> Optional[dict[str, Any]]:
        """Retrieve a session by ID.

        Returns the session dict or ``None`` if not found.
        """
        data = await self._redis.get(_KEY_SESSION.format(sid=session_id))
        if data is not None:
            # Update local cache
            self._local_cache[session_id] = data
            return data

        # Fallback to local cache
        return self._local_cache.get(session_id)

    async def update(
        self,
        session_id: str,
        updates: dict[str, Any],
    ) -> Optional[dict[str, Any]]:
        """Partially update a session.

        Args:
            session_id: Session UUID string.
            updates: Dict of fields to update.

        Returns:
            The updated session dict, or ``None`` if not found.
        """
        session = await self.get(session_id)
        if session is None:
            return None

        session.update(updates)
        session["updated_at"] = datetime.now(timezone.utc).isoformat()

        # Persist with appropriate TTL
        status = session.get("status", "pending")
        if status in ("completed", "failed"):
            ttl = settings.REDIS_SESSION_COMPLETED_TTL
        else:
            ttl = settings.REDIS_SESSION_TTL

        await self._redis.set(
            _KEY_SESSION.format(sid=session_id),
            session,
            ttl=ttl,
        )

        # Update local cache
        self._local_cache[session_id] = dict(session)

        logger.debug("SessionStore updated: id={}, fields={}", session_id, set(updates.keys()))

        # Increment completion metrics
        try:
            from app.core.metrics import ade_sessions_completed_total
            status = session.get("status", "")
            if status in ("completed", "failed"):
                ade_sessions_completed_total.labels(status=status).inc()
        except Exception:
            pass

        return session

    async def delete(self, session_id: str) -> bool:
        """Delete a session and all associated data (events, ideas)."""
        existed = await self._redis.delete(_KEY_SESSION.format(sid=session_id))
        await self._redis.delete(_KEY_SESSION_EVENTS.format(sid=session_id))
        await self._redis.delete(_KEY_SESSION_IDEAS.format(sid=session_id))
        await self._redis.zrem(_KEY_SESSION_INDEX, session_id)

        # Clean local cache
        self._local_cache.pop(session_id, None)
        self._local_events.pop(session_id, None)

        return existed or session_id in self._local_cache

    async def exists(self, session_id: str) -> bool:
        """Check whether a session exists."""
        exists = await self._redis.exists(_KEY_SESSION.format(sid=session_id))
        if not exists:
            return session_id in self._local_cache
        return exists

    # ── Listing ──────────────────────────────────────────────────────────

    async def list(
        self,
        skip: int = 0,
        limit: int = 50,
        status_filter: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        """List sessions with pagination and optional status filter.

        Sessions are returned newest-first.
        """
        # Get session IDs from sorted set, newest first
        ids = await self._redis.zrange(
            _KEY_SESSION_INDEX,
            start=0,
            stop=-1,
            desc=True,
        )

        if not ids:
            # Fallback to local cache keys
            ids = sorted(
                self._local_cache.keys(),
                key=lambda sid: self._local_cache[sid].get("created_at", ""),
                reverse=True,
            )

        sessions = []
        for sid in ids[skip : skip + limit]:
            session = await self.get(sid)
            if session is not None:
                if status_filter is None or session.get("status") == status_filter:
                    sessions.append(session)

        return sessions

    # ── Event logging ────────────────────────────────────────────────────

    async def add_event(
        self,
        session_id: str,
        event_type: str,
        payload: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """Append a timeline event to the session's event log.

        Returns the event dict that was stored.
        """
        event = {
            "event_type": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "payload": payload or {},
        }

        # Store in Redis as a list
        events_key = _KEY_SESSION_EVENTS.format(sid=session_id)
        existing_events = await self._redis.get(events_key) or []
        existing_events.append(event)
        await self._redis.set(events_key, existing_events, ttl=settings.REDIS_SESSION_COMPLETED_TTL)

        # Local fallback
        if session_id not in self._local_events:
            self._local_events[session_id] = []
        self._local_events[session_id].append(event)

        return event

    async def get_events(
        self,
        session_id: str,
        skip: int = 0,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Retrieve timeline events for a session."""
        events_key = _KEY_SESSION_EVENTS.format(sid=session_id)
        events = await self._redis.get(events_key)

        if events is None:
            events = self._local_events.get(session_id, [])

        return events[skip : skip + limit]

    # ── Ideas management ─────────────────────────────────────────────────

    async def save_ideas(
        self,
        session_id: str,
        ideas: dict[str, dict[str, Any]],
    ) -> None:
        """Save ideas for a session.

        Args:
            session_id: Session UUID string.
            ideas: Dict mapping idea_id → idea_data.
        """
        ideas_key = _KEY_SESSION_IDEAS.format(sid=session_id)
        await self._redis.set(ideas_key, ideas, ttl=settings.REDIS_SESSION_COMPLETED_TTL)

    async def get_ideas(
        self,
        session_id: str,
    ) -> dict[str, dict[str, Any]]:
        """Retrieve all ideas for a session."""
        ideas_key = _KEY_SESSION_IDEAS.format(sid=session_id)
        ideas = await self._redis.get(ideas_key)
        return ideas or {}

    async def delete_ideas(self, session_id: str) -> None:
        """Delete all ideas for a session."""
        ideas_key = _KEY_SESSION_IDEAS.format(sid=session_id)
        await self._redis.delete(ideas_key)

    # ── Session restore ──────────────────────────────────────────────────

    async def restore_active_sessions(self) -> list[dict[str, Any]]:
        """Scan Redis for sessions with active (non-terminal) statuses.

        Called during application startup to restore in-progress sessions
        into the local cache.

        Returns the list of restored sessions.
        """
        restored = []
        ids = await self._redis.zrange(_KEY_SESSION_INDEX, desc=True)

        for sid in ids:
            session = await self.get(sid)
            if session is None:
                continue

            status = session.get("status", "")
            terminal_statuses = {"completed", "failed", "cancelled"}
            if status not in terminal_statuses:
                # Restore to local cache
                self._local_cache[sid] = session
                restored.append(session)
                logger.info("Restored active session: id={}, status={}", sid, status)

        logger.info("Session restore complete: {} active sessions restored", len(restored))
        return restored

    # ── Health ────────────────────────────────────────────────────────────

    async def count(self) -> int:
        """Return the total number of sessions stored."""
        ids = await self._redis.zrange(_KEY_SESSION_INDEX)
        if not ids:
            return len(self._local_cache)
        return len(ids)
