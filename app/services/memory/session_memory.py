import redis
import json
from app.core.config import settings
from loguru import logger
from typing import Optional, Dict, Any

class SessionMemory:
    """Manages active session state caching and pub/sub events using Redis."""

    def __init__(self):
        try:
            self.client = redis.Redis.from_url(
                settings.REDIS_URL,
                decode_responses=True
            )
            # Ping check
            self.client.ping()
            logger.info("Connected to Redis Session Memory successfully.")
        except Exception as e:
            logger.warning(f"Failed to connect to Redis. Session memory running in fallback memory mode: {e}")
            self.client = None
            self._fallback_db: Dict[str, str] = {}

    def get_state(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve the cached state of a session."""
        key = f"session:{session_id}:state"
        try:
            if self.client:
                data = self.client.get(key)
            else:
                data = self._fallback_db.get(key)
            return json.loads(data) if data else None
        except Exception as e:
            logger.error(f"Error reading session state from Redis: {e}")
            return None

    def set_state(self, session_id: str, state: Dict[str, Any], expiry: int = 3600) -> bool:
        """Cache the state of a session with an expiration time."""
        key = f"session:{session_id}:state"
        try:
            val_str = json.dumps(state)
            if self.client:
                self.client.setex(key, expiry, val_str)
            else:
                self._fallback_db[key] = val_str
            return True
        except Exception as e:
            logger.error(f"Error writing session state to Redis: {e}")
            return False

    def publish_event(self, session_id: str, event_type: str, payload: dict) -> int:
        """Publishes an event to a Redis channel for real-time WebSocket broadcasting."""
        channel = f"channel:session:{session_id}"
        message = json.dumps({"type": event_type, **payload})
        try:
            if self.client:
                return self.client.publish(channel, message)
            return 0
        except Exception as e:
            logger.error(f"Failed to publish Redis pub/sub event: {e}")
            return 0

# Singleton instance
session_memory = SessionMemory()
