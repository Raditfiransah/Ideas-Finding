"""
WebSocket connection manager for real-time session communication.

Manages per-session WebSocket connections, broadcasts events to all clients
in a session, handles client-initiated control messages (pause / resume /
cancel), and maintains an in-memory event log for replay purposes.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from fastapi import WebSocket, WebSocketDisconnect

# ── In-memory stores ─────────────────────────────────────────────────────────

# {session_id: {client_id: WebSocket}}
active_connections: dict[str, dict[str, WebSocket]] = {}

# {session_id: [events]}
session_event_logs: dict[str, list[dict[str, Any]]] = {}

# Module-level app state reference (set during WebSocket connection for SessionStore access)
_app_state: Optional[Any] = None


async def _get_store(app_state: Optional[Any] = None) -> Optional[Any]:
    """Get SessionStore from app state if available."""
    state = app_state or _app_state
    if state is None:
        return None
    try:
        redis_manager = getattr(state, "redis_manager", None)
        if redis_manager is None:
            return None
        from app.services.cache.session_store import SessionStore

        return SessionStore(redis_manager)
    except Exception:
        return None


# ── Connection management ────────────────────────────────────────────────────


async def connect_to_session(
    session_id: str, client_id: str, websocket: WebSocket
) -> None:
    """Accept a WebSocket connection and register the client in the session.

    Parameters
    ----------
    session_id:
        Unique identifier for the discussion session.
    client_id:
        Unique identifier for the connecting client.
    websocket:
        The FastAPI WebSocket instance to register.
    """
    await websocket.accept()
    if session_id not in active_connections:
        active_connections[session_id] = {}
    active_connections[session_id][client_id] = websocket

    await websocket.send_json({
        "type": "connected",
        "session_id": session_id,
        "client_id": client_id,
        "timestamp": datetime.utcnow().isoformat(),
    })


async def disconnect_from_session(session_id: str, client_id: str) -> None:
    """Remove a client from the session's connection pool.

    If the session no longer has any connected clients its entry is
    cleaned up entirely.

    Parameters
    ----------
    session_id:
        Unique identifier for the discussion session.
    client_id:
        Unique identifier for the client to remove.
    """
    connections = active_connections.get(session_id)
    if connections is None:
        return
    connections.pop(client_id, None)
    if not connections:
        del active_connections[session_id]


async def broadcast_to_session(
    session_id: str, message: dict[str, Any]
) -> None:
    """Deliver a message to every connected client in a session.

    The message is also persisted in the session event log for later
    replay. Clients that fail to receive the message are automatically
    disconnected.

    Parameters
    ----------
    session_id:
        Unique identifier for the discussion session.
    message:
        JSON-serialisable payload to broadcast.
    """
    connections = active_connections.get(session_id, {})
    disconnected: list[str] = []

    # Persist event for replay
    if session_id not in session_event_logs:
        session_event_logs[session_id] = []
    session_event_logs[session_id].append(message)

    for client_id, ws in connections.items():
        try:
            await ws.send_json(message)
        except Exception:
            disconnected.append(client_id)

    # Persist event to session store
    event_type = message.get("type", "")
    if any(event_type.startswith(prefix) for prefix in ("session.", "agent.", "idea.")):
        try:
            store = await _get_store()
            if store is not None:
                await store.add_event(session_id, event_type, message)
        except Exception:
            pass  # Silent fail — don't break WebSocket for storage issues

    for client_id in disconnected:
        await disconnect_from_session(session_id, client_id)


async def send_to_client(
    session_id: str, client_id: str, message: dict[str, Any]
) -> None:
    """Deliver a message to a specific client within a session.

    Parameters
    ----------
    session_id:
        Unique identifier for the discussion session.
    client_id:
        Unique identifier for the target client.
    message:
        JSON-serialisable payload to send.
    """
    ws = active_connections.get(session_id, {}).get(client_id)
    if ws is not None:
        await ws.send_json(message)


# ── Message handling ─────────────────────────────────────────────────────────


async def handle_client_message(
    session_id: str, client_id: str, message: dict[str, Any]
) -> None:
    """Process an incoming JSON message from a WebSocket client.

    Supported message types:

    * ``ping`` — replies with a ``pong``.
    * ``session.pause`` — broadcasts ``session.paused`` to the session.
    * ``session.resume`` — broadcasts ``session.resumed`` to the session.
    * ``session.cancel`` — broadcasts ``session.cancelled`` to the session.
    * ``query.ideas`` — replies with the current list of ideas (MVP stub).

    Parameters
    ----------
    session_id:
        Unique identifier for the discussion session.
    client_id:
        Unique identifier for the originating client.
    message:
        The parsed JSON payload received from the client.
    """
    msg_type = message.get("type", "")

    if msg_type == "ping":
        await send_to_client(
            session_id,
            client_id,
            {"type": "pong", "timestamp": datetime.utcnow().isoformat()},
        )

    elif msg_type == "session.pause":
        # TODO: trigger pause via orchestrator
        await broadcast_to_session(
            session_id,
            {
                "type": "session.paused",
                "session_id": session_id,
                "timestamp": datetime.utcnow().isoformat(),
            },
        )

    elif msg_type == "session.resume":
        # TODO: trigger resume via orchestrator
        await broadcast_to_session(
            session_id,
            {
                "type": "session.resumed",
                "session_id": session_id,
                "timestamp": datetime.utcnow().isoformat(),
            },
        )

    elif msg_type == "session.cancel":
        # TODO: trigger cancel via orchestrator
        await broadcast_to_session(
            session_id,
            {
                "type": "session.cancelled",
                "session_id": session_id,
                "timestamp": datetime.utcnow().isoformat(),
            },
        )

    elif msg_type == "query.ideas":
        # Return ideas from session (mock for MVP)
        await send_to_client(
            session_id,
            client_id,
            {
                "type": "ideas.list",
                "ideas": [],
                "session_id": session_id,
            },
        )

    else:
        await send_to_client(
            session_id,
            client_id,
            {
                "type": "error",
                "message": f"Unknown message type: {msg_type}",
            },
        )


# ── FastAPI WebSocket endpoint ───────────────────────────────────────────────


async def websocket_endpoint(
    websocket: WebSocket,
    session_id: str,
    client_id: Optional[str] = None,
) -> None:
    """WebSocket endpoint for real-time session updates.

    This function is designed to be used as a FastAPI ``websocket`` route
    handler.  It accepts the connection, registers the client, and enters
    a read loop that delegates incoming JSON payloads to
    :func:`handle_client_message`.  On disconnect it cleans up and notifies
    remaining session participants.

    Parameters
    ----------
    websocket:
        The FastAPI WebSocket instance for this connection.
    session_id:
        Path/query parameter identifying the discussion session.
    client_id:
        Optional client identifier.  If omitted a random short UUID is
        generated.
    """
    global _app_state
    if client_id is None:
        client_id = str(uuid.uuid4())[:8]

    # Cache app state reference for SessionStore access
    if _app_state is None:
        _app_state = getattr(websocket, "app", None)

    await connect_to_session(session_id, client_id, websocket)

    try:
        while True:
            data = await websocket.receive_json()
            await handle_client_message(session_id, client_id, data)

    except WebSocketDisconnect:
        await disconnect_from_session(session_id, client_id)
        await broadcast_to_session(
            session_id,
            {
                "type": "client.disconnected",
                "client_id": client_id,
                "timestamp": datetime.utcnow().isoformat(),
            },
        )
    except Exception:
        await disconnect_from_session(session_id, client_id)
