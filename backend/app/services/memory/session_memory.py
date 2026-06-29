"""
Session state management backed by in-memory storage.

Provides a lightweight ``SessionMemory`` class that tracks agent status,
ideas, and session-level metadata.  In production this will be replaced by
a Redis-backed implementation; for the MVP all state is kept in a plain
dictionary.

State changes that are relevant to front-end consumers (e.g. agent status
updates) are automatically broadcast via the WebSocket connection manager.
"""

from __future__ import annotations

from typing import Any, Optional


class SessionMemory:
    """Per-session state store.

    Wraps a Python dictionary that can later be swapped for a Redis cache
    without changing the public interface.

    Parameters
    ----------
    session_id:
        Unique identifier for the discussion session this store belongs to.
    """

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self._store: dict[str, Any] = {}

    # ── Generic key/value helpers ─────────────────────────────────────────

    async def set_state(self, key: str, value: Any) -> None:
        """Persist a value under an arbitrary key.

        Parameters
        ----------
        key:
            State key (namespaced by convention, e.g. ``agent:<id>``).
        value:
            Any JSON-serialisable value.
        """
        self._store[key] = value

    async def get_state(self, key: str) -> Optional[Any]:
        """Retrieve a previously stored value.

        Parameters
        ----------
        key:
            State key to look up.

        Returns
        -------
        The stored value, or ``None`` when the key does not exist.
        """
        return self._store.get(key)

    # ── Agent-specific helpers ────────────────────────────────────────────

    async def set_agent_status(
        self, agent_id: str, status: str, progress: float = 0.0
    ) -> None:
        """Update an agent's status and broadcast the change to all clients.

        Parameters
        ----------
        agent_id:
            Unique identifier of the agent.
        status:
            Human-readable status string (e.g. ``"generating"``,
            ``"reviewing"``, ``"done"``).
        progress:
            Optional progress indicator between 0 and 1 (default 0).
        """
        from app.api.websocket import broadcast_to_session  # noqa: PLC0415

        self._store[f"agent:{agent_id}"] = {
            "status": status,
            "progress": progress,
        }
        await broadcast_to_session(
            self.session_id,
            {
                "type": "agent.status_changed",
                "agent_id": agent_id,
                "status": status,
                "progress": progress,
            },
        )

    # ── Session-level helpers ─────────────────────────────────────────────

    async def get_session_stats(self) -> dict[str, Any]:
        """Return a summary snapshot of the current session state.

        Returns
        -------
        Dictionary containing the number of registered agents, ideas, and
        the overall session status.
        """
        return {
            "agents": sum(1 for k in self._store if k.startswith("agent:")),
            "ideas": len(self._store.get("ideas", [])),
            "status": self._store.get("status", "unknown"),
        }
