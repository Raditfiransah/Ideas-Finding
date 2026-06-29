"""
Semantic search over ideas and memories stored in Qdrant.

Provides high-level search and indexing operations that combine
embedding generation with Qdrant vector search.
"""

from __future__ import annotations

from typing import Any, Optional

from loguru import logger

from app.core.config import settings
from app.services.vector.collection_manager import (
    COLLECTION_DEDUP_TEMP,
    COLLECTION_IDEAS_PREFIX,
    COLLECTION_MEMORIES,
    COLLECTION_SESSION_MEMORIES_PREFIX,
)
from app.services.vector.qdrant_manager import QdrantManager


class SemanticSearch:
    """High-level semantic search operations over ideas and memories."""

    def __init__(self, qdrant: QdrantManager) -> None:
        self._qdrant = qdrant

    async def _get_embedding(self, text: str) -> list[float]:
        """Generate embedding using the app's embedding service."""
        try:
            from app.services.llm.embedding_service import EmbeddingService
            svc = EmbeddingService(provider=settings.LLM_DEFAULT_PROVIDER)
            return await svc.embed(text)
        except Exception as exc:
            logger.warning("Embedding failed in semantic search: {}", exc)
            dim = 1536 if settings.LLM_DEFAULT_PROVIDER == "openai" else 768
            return [0.0] * dim

    async def index_idea(self, session_id: str, idea_data: dict[str, Any]) -> bool:
        """Embed and index a single idea into the session's Qdrant collection."""
        collection = f"{COLLECTION_IDEAS_PREFIX}{session_id}"
        text = idea_data.get("content") or idea_data.get("summary") or idea_data.get("title", "")
        if not text:
            return False
        vector = await self._get_embedding(text)
        point = {
            "id": idea_data.get("id", str(idea_data.get("_id", ""))),
            "vector": vector,
            "payload": {
                "idea_id": idea_data.get("id", ""),
                "content": text[:500],
                "agent_id": idea_data.get("agent_id") or idea_data.get("agent_type", ""),
                "score": idea_data.get("score", 0.0) or idea_data.get("confidence", 0.0),
                "session_id": session_id,
                "created_at": str(idea_data.get("created_at", "")),
            },
        }
        result = await self._qdrant.upsert(collection, [point])
        return result > 0

    async def bulk_index_ideas(self, session_id: str, ideas: list[dict[str, Any]]) -> int:
        """Index multiple ideas in batch."""
        if not ideas:
            return 0
        collection = f"{COLLECTION_IDEAS_PREFIX}{session_id}"
        points = []
        texts = []
        idea_map = {}
        for idea in ideas:
            text = idea.get("content") or idea.get("summary") or idea.get("title", "")
            if not text:
                continue
            idea_id = idea.get("id", "")
            texts.append(text)
            idea_map[idea_id] = idea
        if not texts:
            return 0
        try:
            from app.services.llm.embedding_service import EmbeddingService
            svc = EmbeddingService(provider=settings.LLM_DEFAULT_PROVIDER)
            vectors = await svc.embed_batch(texts)
        except Exception as exc:
            logger.warning("Batch embedding failed: {}", exc)
            vectors = [await self._get_embedding(t) for t in texts]
        for (idea_id, idea), vec in zip(idea_map.items(), vectors):
            points.append({
                "id": idea_id or str(hash(texts[0])),
                "vector": vec,
                "payload": {
                    "idea_id": idea_id,
                    "content": (idea.get("content") or idea.get("summary") or "")[:500],
                    "agent_id": idea.get("agent_id") or idea.get("agent_type", ""),
                    "score": idea.get("score", 0.0) or idea.get("confidence", 0.0),
                    "session_id": session_id,
                    "created_at": str(idea.get("created_at", "")),
                },
            })
        result = await self._qdrant.upsert(collection, points)
        return result

    async def index_memory(self, memory_entry: dict[str, Any]) -> bool:
        """Index a long-term memory entry."""
        text = memory_entry.get("content", "")
        if not text:
            return False
        vector = await self._get_embedding(text)
        point = {
            "id": memory_entry.get("id", ""),
            "vector": vector,
            "payload": {
                "memory_id": memory_entry.get("id", ""),
                "content": text[:500],
                "type": memory_entry.get("type", "knowledge"),
                "session_id": memory_entry.get("session_id", ""),
                "importance": memory_entry.get("importance", 0.5),
                "created_at": str(memory_entry.get("created_at", "")),
            },
        }
        result = await self._qdrant.upsert(COLLECTION_MEMORIES, [point])
        return result > 0

    async def index_session_memory(self, session_id: str, memory_entry: dict[str, Any]) -> bool:
        """Index a session-specific memory entry."""
        collection = f"{COLLECTION_SESSION_MEMORIES_PREFIX}{session_id}"
        text = memory_entry.get("content", "")
        if not text:
            return False
        vector = await self._get_embedding(text)
        point = {
            "id": memory_entry.get("id", ""),
            "vector": vector,
            "payload": {
                "memory_id": memory_entry.get("id", ""),
                "content": text[:500],
                "type": memory_entry.get("type", "knowledge"),
                "session_id": session_id,
                "importance": memory_entry.get("importance", 0.5),
                "created_at": str(memory_entry.get("created_at", "")),
            },
        }
        result = await self._qdrant.upsert(collection, [point])
        return result > 0

    async def search_similar_ideas(self, session_id: str, query_text: str, limit: int = 10, score_threshold: Optional[float] = None) -> list[dict[str, Any]]:
        """Search for ideas similar to the query text within a session."""
        collection = f"{COLLECTION_IDEAS_PREFIX}{session_id}"
        vector = await self._get_embedding(query_text)
        results = await self._qdrant.search(
            collection_name=collection,
            vector=vector,
            limit=limit,
            score_threshold=score_threshold or settings.VECTOR_SIMILARITY_THRESHOLD,
        )
        return results

    async def search_similar_memories(self, query_text: str, limit: int = 5, score_threshold: Optional[float] = None) -> list[dict[str, Any]]:
        """Search for long-term memories similar to the query text."""
        vector = await self._get_embedding(query_text)
        results = await self._qdrant.search(
            collection_name=COLLECTION_MEMORIES,
            vector=vector,
            limit=limit,
            score_threshold=score_threshold,
        )
        return results

    async def search_session_memories(self, session_id: str, query_text: str, limit: int = 5) -> list[dict[str, Any]]:
        """Search within a session's specific memory collection."""
        collection = f"{COLLECTION_SESSION_MEMORIES_PREFIX}{session_id}"
        vector = await self._get_embedding(query_text)
        results = await self._qdrant.search(collection_name=collection, vector=vector, limit=limit)
        return results

    async def find_duplicates(self, text: str, existing_texts: list[str], threshold: float = 0.85) -> list[dict[str, Any]]:
        """Check if text is similar to any of the existing_texts."""
        if not existing_texts:
            return []
        query_vec = await self._get_embedding(text)
        collection = COLLECTION_DEDUP_TEMP
        await self._qdrant.recreate_collection(collection, vector_size=len(query_vec))
        points = []
        for i, existing in enumerate(existing_texts):
            vec = await self._get_embedding(existing)
            points.append({"id": str(i), "vector": vec, "payload": {"text": existing[:300], "index": i}})
        await self._qdrant.upsert(collection, points)
        results = await self._qdrant.search(collection_name=collection, vector=query_vec, limit=5, score_threshold=threshold)
        await self._qdrant.delete_collection(collection)
        return results
