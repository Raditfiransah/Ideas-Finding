import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from uuid import UUID
from loguru import logger

class WebSocketManager:
    """Manages WebSocket connections for real-time updates."""

    def __init__(self):
        # {session_id: {client_id: WebSocket}}
        self.active_connections: dict[UUID, dict[str, WebSocket]] = {}
        self._lock = asyncio.Lock()

    async def connect(self, session_id: UUID, client_id: str, websocket: WebSocket):
        async with self._lock:
            await websocket.accept()
            if session_id not in self.active_connections:
                self.active_connections[session_id] = {}
            self.active_connections[session_id][client_id] = websocket
            logger.info(f"WebSocket client {client_id} connected to session {session_id}")

    async def disconnect(self, session_id: UUID, client_id: str):
        async with self._lock:
            if session_id in self.active_connections:
                self.active_connections[session_id].pop(client_id, None)
                if not self.active_connections[session_id]:
                    del self.active_connections[session_id]
            logger.info(f"WebSocket client {client_id} disconnected from session {session_id}")

    async def broadcast(self, session_id: UUID, message: dict):
        """Broadcast message to all clients in a session."""
        async with self._lock:
            connections = dict(self.active_connections.get(session_id, {}))
            disconnected = []

        for client_id, ws in connections.items():
            try:
                await ws.send_json(message)
            except Exception as e:
                logger.error(f"Error sending message to WebSocket client {client_id}: {e}")
                disconnected.append(client_id)

        if disconnected:
            async with self._lock:
                for client_id in disconnected:
                    self.active_connections.get(session_id, {}).pop(client_id, None)
                if session_id in self.active_connections and not self.active_connections[session_id]:
                    del self.active_connections[session_id]

ws_manager = WebSocketManager()
ws_router = APIRouter()

@ws_router.websocket("/ws/{session_id}/{client_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    session_id: UUID,
    client_id: str,
):
    await ws_manager.connect(session_id, client_id, websocket)
    try:
        while True:
            # Keep connection alive & handle incoming client messages if any
            data = await websocket.receive_json()
            logger.info(f"Received data from WebSocket client {client_id}: {data}")
    except WebSocketDisconnect:
        await ws_manager.disconnect(session_id, client_id)
    except Exception as e:
        logger.error(f"WebSocket error in session {session_id} for client {client_id}: {e}")
        await ws_manager.disconnect(session_id, client_id)
