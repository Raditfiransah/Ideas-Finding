"""
Long-term memory service with Redis (metadata) + Qdrant (vectors) storage.

Provides persistent storage for agent memories, session contexts, and
knowledge accumulation across sessions.  Supports semantic search,
importance-based retrieval, and automatic consolidation.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

from loguru import logger

from app.core.config import settings
from app.models.memory import MemoryEntry, MemoryType
from app.services.cache.redis_manager import RedisManager
from app.services.vector.qdrant_manager import QdrantManager


# Key patterns for Redis
_KEY_MEMORY = "memory:{mid}"
_KEY_SESSION_MEMORIES = "session:{sid}:memories"
_KEY_AGENT_MEMORIES = "agent:{aid}:memories"


class MemoryService:
    """Long-term memory service with semantic search and consolidation.

    Usage::

        svc = MemoryService(redis_manager, qdrant_manager)
        entry = await svc.store(MemoryEntry(...))
        results = await svc.search("query text")
        context = await svc.get_context_for_session(session_id, "user prompt")
    """

    def __init__(
        self,
        redis: RedisManager,
        qdrant: QdrantManager,
    ) -> None:
        self._redis = redis
        self._qdrant = qdrant
        self._local_store: dict[str, MemoryEntry] = {}
        """In-memory fallback store."""

    # ── CRUD ─────────────────────────────────────────────────────────────

    async def store(self, entry: MemoryEntry) -> MemoryEntry:
        """Store a memory entry.

        Persists metadata to Redis and (optionally) vector to Qdrant.

        Args:
            entry: The ``MemoryEntry`` to store.

        Returns:
            The stored entry (with generated ID if not provided).
        """
        # Ensure ID
        if not entry.id:
            entry.id = uuid4()

        # Serialize for Redis
        data = entry.model_dump(mode="json")
        key = _KEY_MEMORY.format(mid=str(entry.id))
        ttl = entry.ttl_seconds or settings.REDIS_SESSION_COMPLETED_TTL

        await self._redis.set(key, data, ttl=ttl)

        # Add to session index
        session_key = _KEY_SESSION_MEMORIES.format(sid=str(entry.session_id))
        await self._redis.sadd(session_key, str(entry.id))

        # Index vector in Qdrant if we have content
        if entry.content and entry.type in (MemoryType.KNOWLEDGE, MemoryType.LONG_TERM):
            await self._index_vector(entry)

        # Local fallback
        self._local_store[str(entry.id)] = entry

        logger.debug("Memory stored: id={}, type={}", entry.id, entry.type.value)

        # Increment metrics
        try:
            from app.core.metrics import ade_memory_operations_total
            ade_memory_operations_total.labels(operation="store").inc()
        except Exception:
            pass

        return entry

    async def get(self, memory_id: str) -> Optional[MemoryEntry]:
        """Retrieve a memory entry by ID."""
        key = _KEY_MEMORY.format(mid=memory_id)
        data = await self._redis.get(key)
        if data is not None:
            return MemoryEntry(**data)

        # Local fallback
        entry = self._local_store.get(memory_id)
        return entry

    async def delete(self, memory_id: str) -> bool:
        """Delete a memory entry."""
        entry = await self.get(memory_id)
        if entry is None:
            return False

        key = _KEY_MEMORY.format(mid=memory_id)
        await self._redis.delete(key)

        # Remove from session index
        session_key = _KEY_SESSION_MEMORIES.format(sid=str(entry.session_id))
        await self._redis.srem(session_key, memory_id)

        # Local fallback
        self._local_store.pop(memory_id, None)

        logger.debug("Memory deleted: id={}", memory_id)

        # Increment metrics
        try:
            from app.core.metrics import ade_memory_operations_total
            ade_memory_operations_total.labels(operation="delete").inc()
        except Exception:
            pass

        return True

    async def list_by_session(
        self,
        session_id: str,
        limit: int = 50,
    ) -> list[MemoryEntry]:
        """List all memories associated with a session."""
        session_key = _KEY_SESSION_MEMORIES.format(sid=session_id)
        memory_ids = await self._redis.smembers(session_key)

        if not memory_ids:
            # Fallback: scan local store
            return [
                e for e in self._local_store.values()
                if str(e.session_id) == session_id
            ][:limit]

        entries = []
        for mid in list(memory_ids)[:limit]:
            entry = await self.get(mid)
            if entry is not None:
                entries.append(entry)

        return entries

    # ── Search ───────────────────────────────────────────────────────────

    async def search(
        self,
        query: str,
        type_filter: Optional[MemoryType] = None,
        limit: int = 10,
    ) -> list[MemoryEntry]:
        """Search memories by semantic similarity.

        Args:
            query: Natural language query text.
            type_filter: Optional memory type filter.
            limit: Maximum results.

        Returns:
            List of matching ``MemoryEntry`` objects.
        """
        # Get vector results from Qdrant
        vector_results = await self._search_vectors(query, limit=limit * 2)

        entries = []
        for result in vector_results:
            memory_id = result.get("payload", {}).get("memory_id", "")
            entry = await self.get(memory_id)
            if entry is not None:
                if type_filter is None or entry.type == type_filter:
                    # Attach score
                    entry.metadata["search_score"] = result.get("score", 0.0)
                    entries.append(entry)

        # If Qdrant unavailable, fallback to keyword matching on local store
        if not entries:
            entries = self._keyword_search(query, type_filter, limit)

        # Increment metrics
        try:
            from app.core.metrics import ade_memory_operations_total
            ade_memory_operations_total.labels(operation="search").inc()
        except Exception:
            pass

        return entries[:limit]

    def _keyword_search(
        self,
        query: str,
        type_filter: Optional[MemoryType] = None,
        limit: int = 10,
    ) -> list[MemoryEntry]:
        """Simple keyword-based fallback search."""
        query_lower = query.lower()
        keywords = query_lower.split()

        scored = []
        for entry in self._local_store.values():
            if type_filter is not None and entry.type != type_filter:
                continue
            content_lower = entry.content.lower()
            score = sum(1 for kw in keywords if kw in content_lower)
            if score > 0:
                scored.append((score, entry))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [e for _, e in scored[:limit]]

    # ── Context building ─────────────────────────────────────────────────

    async def get_context_for_session(
        self,
        session_id: str,
        user_prompt: str,
        max_memories: int = 5,
    ) -> str:
        """Build a context string from relevant past memories.

        Searches for memories related to the user prompt and formats them
        as a context block for LLM system prompts.

        Args:
            session_id: Current session ID.
            user_prompt: The user's input prompt.
            max_memories: Maximum number of memories to include.

        Returns:
            A formatted context string (empty string if no memories found).
        """
        # Search globally first
        results = await self.search(
            user_prompt,
            type_filter=MemoryType.LONG_TERM,
            limit=max_memories,
        )

        # Also search session-specific memories
        session_results = await self.search(
            user_prompt,
            limit=max_memories,
        )
        # Filter to this session and merge
        session_specific = [
            r for r in session_results
            if str(r.session_id) == session_id and r.type == MemoryType.SESSION
        ]

        # Deduplicate by ID
        seen_ids = set()
        combined = []
        for entry in results + session_specific:
            if str(entry.id) not in seen_ids:
                seen_ids.add(str(entry.id))
                combined.append(entry)

        if not combined:
            return ""

        lines = ["## Context from Past Sessions\n"]
        for entry in combined[:max_memories]:
            score = entry.metadata.get("search_score", 0.0)
            lines.append(f"- **{entry.key}** (relevance: {score:.2f}): {entry.content[:300]}")
            if entry.metadata:
                meta_summary = ", ".join(
                    f"{k}={v}" for k, v in entry.metadata.items()
                    if k != "search_score"
                )
                if meta_summary:
                    lines[-1] += f" [{meta_summary}]"
            lines[-1] += "\n"

        return "".join(lines)

    async def build_agent_context(
        self,
        agent_id: str,
        session_id: str,
        user_prompt: str,
    ) -> str:
        """Build agent-specific context from memories.

        Combines relevant memories with agent-specific knowledge.

        Args:
            agent_id: The agent's identifier.
            session_id: Current session ID.
            user_prompt: The user's input prompt.

        Returns:
            Context string for agent system prompt enhancement.
        """
        # Get global context first
        context = await self.get_context_for_session(session_id, user_prompt)

        # Get agent-specific memories
        agent_key = _KEY_AGENT_MEMORIES.format(aid=agent_id)
        memory_ids = await self._redis.smembers(agent_key)

        agent_memories = []
        for mid in list(memory_ids)[:3]:
            entry = await self.get(mid)
            if entry is not None:
                agent_memories.append(entry)

        if agent_memories:
            context += "\n## Agent-Specific Knowledge\n"
            for entry in agent_memories:
                context += f"- {entry.key}: {entry.content[:200]}\n"

        return context

    # ── Internal helpers ─────────────────────────────────────────────────

    async def _index_vector(self, entry: MemoryEntry) -> None:
        """Index a memory entry's vector in Qdrant."""
        try:
            from app.services.vector.semantic_search import SemanticSearch

            searcher = SemanticSearch(self._qdrant)
            memory_dict = entry.model_dump(mode="json")
            await searcher.index_memory(memory_dict)
        except Exception as exc:
            logger.warning("Failed to index memory vector: {}", exc)

    async def _search_vectors(
        self,
        query: str,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        """Search Qdrant for similar vectors."""
        try:
            from app.services.vector.semantic_search import SemanticSearch

            searcher = SemanticSearch(self._qdrant)
            return await searcher.search_similar_memories(query, limit=limit)
        except Exception as exc:
            logger.warning("Vector search failed: {}", exc)
            return []

    # ── Batch store from deliberation results ────────────────────────────

    async def store_session_results(
        self,
        session_id: str,
        ideas: list[dict[str, Any]],
        final_output: Optional[dict[str, Any]] = None,
    ) -> int:
        """Store deliberation results as session memories.

        Creates a consolidated ``LONG_TERM`` memory from the session's ideas
        and individual ``SESSION`` memories for each idea.

        Returns the number of memories created.
        """
        count = 0
        # Store individual ideas as session memories
        for idea in ideas:
            content = idea.get("content") or idea.get("summary") or ""
            if not content:
                continue

            entry = MemoryEntry(
                id=uuid4(),
                session_id=UUID(session_id),
                type=MemoryType.SESSION,
                key=f"idea_{idea.get('agent_type', 'unknown')}",
                content=content[:5000],
                metadata={
                    "agent_id": idea.get("agent_type", ""),
                    "score": idea.get("confidence", 0.0) or idea.get("score", 0.0),
                    "source": "deliberation",
                },
                importance=0.6,
            )
            await self.store(entry)
            count += 1

        # Store consolidated output as long-term memory
        if final_output:
            output_text = str(final_output.get("summary", "")) or str(final_output.get("conclusion", ""))
            if output_text:
                entry = MemoryEntry(
                    id=uuid4(),
                    session_id=UUID(session_id),
                    type=MemoryType.LONG_TERM,
                    key="deliberation_result",
                    content=output_text[:10000],
                    metadata={"source": "deliberation", "session_id": session_id},
                    importance=0.8,
                )
                await self.store(entry)
                count += 1

        logger.info("Stored {} memories from session results", count)
        return count
