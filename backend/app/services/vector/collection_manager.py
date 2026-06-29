"""
Collection lifecycle management for Qdrant vector collections.

Handles creation, deletion, and enumeration of named vector collections
used by the ADE backend for idea storage, memory, and deduplication.
"""

from __future__ import annotations

from typing import Any

from loguru import logger

from app.core.config import settings
from app.services.vector.qdrant_manager import QdrantManager


VECTOR_SIZES: dict[str, int] = {
    "openai": 1536,
    "ollama": 768,
    "lm_studio": 768,
}

COLLECTION_IDEAS_PREFIX = "ideas_"
COLLECTION_MEMORIES = "memories"
COLLECTION_DEDUP_TEMP = "dedup_temp"
COLLECTION_SESSION_MEMORIES_PREFIX = "session_memories_"


class CollectionManager:
    """Manages Qdrant collections for ideas, memories, and temporary storage."""

    def __init__(self, qdrant: QdrantManager) -> None:
        self._qdrant = qdrant

    async def ensure_collections(self) -> dict[str, bool]:
        """Create default collections if they don't already exist."""
        results: dict[str, bool] = {}
        results[COLLECTION_MEMORIES] = await self._ensure_collection(COLLECTION_MEMORIES)
        results[COLLECTION_DEDUP_TEMP] = await self._ensure_collection(COLLECTION_DEDUP_TEMP)
        return results

    async def ensure_session_collection(self, session_id: str) -> bool:
        """Ensure a per-session ideas collection exists."""
        name = f"{COLLECTION_IDEAS_PREFIX}{session_id}"
        return await self._ensure_collection(name)

    async def ensure_session_memories_collection(self, session_id: str) -> bool:
        """Ensure a per-session memories collection exists."""
        name = f"{COLLECTION_SESSION_MEMORIES_PREFIX}{session_id}"
        return await self._ensure_collection(name)

    async def _ensure_collection(self, name: str) -> bool:
        """Create a collection if it doesn't already exist."""
        if await self._qdrant.collection_exists(name):
            return False
        vector_size = self._get_vector_size()
        return await self._qdrant.create_collection(collection_name=name, vector_size=vector_size)

    async def get_collection_info(self, name: str) -> dict[str, Any]:
        """Return statistics for a collection."""
        return await self._qdrant.get_collection_info(name)

    async def list_session_collections(self) -> list[str]:
        """List all per-session idea collections currently stored."""
        all_collections = []
        if self._qdrant._available and self._qdrant._client is not None:
            try:
                response = await self._qdrant._client.get_collections()
                for c in response.collections:
                    if c.name.startswith(COLLECTION_IDEAS_PREFIX):
                        all_collections.append(c.name)
            except Exception:
                pass
        for name in list(self._qdrant._collections.keys()):
            if name.startswith(COLLECTION_IDEAS_PREFIX) and name not in all_collections:
                all_collections.append(name)
        return all_collections

    async def delete_session_collection(self, session_id: str) -> bool:
        """Delete a per-session ideas collection."""
        name = f"{COLLECTION_IDEAS_PREFIX}{session_id}"
        return await self._qdrant.delete_collection(name)

    async def delete_session_memories_collection(self, session_id: str) -> bool:
        """Delete a per-session memories collection."""
        name = f"{COLLECTION_SESSION_MEMORIES_PREFIX}{session_id}"
        return await self._qdrant.delete_collection(name)

    def _get_vector_size(self) -> int:
        provider = settings.LLM_DEFAULT_PROVIDER.lower()
        return VECTOR_SIZES.get(provider, 768)
