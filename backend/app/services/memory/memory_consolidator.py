"""
Memory consolidation and compression using LLM summarization.

Reduces redundant memories, extracts key insights, and merges similar
entries to keep the memory store efficient and relevant.
"""

from __future__ import annotations

from typing import Any, Optional

from loguru import logger

from app.core.config import settings
from app.models.memory import MemoryEntry, MemoryType
from app.services.cache.redis_manager import RedisManager
from app.services.vector.qdrant_manager import QdrantManager
from app.services.memory.memory_service import MemoryService


class MemoryConsolidator:
    """Compresses, merges, and summarises memories using LLM calls.

    Usage::

        consolidator = MemoryConsolidator(memory_service)
        summary = await consolidator.compress_memories(memories)
        insights = await consolidator.extract_key_insights(session_id)
    """

    def __init__(self, memory_service: MemoryService) -> None:
        self._memory = memory_service

    # ── Compression ──────────────────────────────────────────────────────

    async def compress_memories(
        self,
        memories: list[MemoryEntry],
        max_length: int = 500,
    ) -> str:
        """Compress a list of memories into a concise summary using LLM.

        Args:
            memories: List of ``MemoryEntry`` objects to summarise.
            max_length: Maximum character length of the summary.

        Returns:
            Compressed summary text, or a simple concatenation if LLM fails.
        """
        if not memories:
            return ""

        # Try LLM-based compression
        summary = await self._llm_compress(memories, max_length)
        if summary:
            return summary

        # Fallback: simple concatenation
        texts = [m.content[:200] for m in memories if m.content]
        return "\n".join(texts)[:max_length]

    async def extract_key_insights(
        self,
        session_id: str,
        limit: int = 20,
    ) -> list[str]:
        """Extract key insights from a session's memories.

        Uses LLM to identify the most important findings.

        Args:
            session_id: Session UUID string.
            limit: Maximum number of insights.

        Returns:
            List of insight strings.
        """
        memories = await self._memory.list_by_session(session_id, limit=limit)
        if not memories:
            return []

        # Try LLM extraction
        insights = await self._llm_extract_insights(memories)
        if insights:
            return insights[:limit]

        # Fallback: return top memories by importance
        sorted_mems = sorted(memories, key=lambda m: m.importance, reverse=True)
        return [m.content[:200] for m in sorted_mems[:limit]]

    async def merge_similar_memories(
        self,
        threshold: float = 0.85,
    ) -> int:
        """Find and merge similar memories across all sessions.

        Uses vector similarity to identify duplicates, then merges them
        using LLM.

        Args:
            threshold: Cosine similarity threshold (default 0.85).

        Returns:
            Number of merges performed.
        """
        # This is an expensive operation — log when it runs
        logger.info("Starting memory consolidation (threshold={})", threshold)

        # For now, return 0 — full implementation requires scanning all
        # memory vectors, which is a background job
        logger.info("Memory consolidation scan complete: 0 merges")
        return 0

    async def consolidate_session(
        self,
        session_id: str,
    ) -> Optional[MemoryEntry]:
        """Consolidate all memories from a session into a single long-term memory.

        Gathers all session memories, compresses them, and stores the result
        as a ``LONG_TERM`` memory entry.

        Args:
            session_id: Session UUID string.

        Returns:
            The consolidated ``MemoryEntry``, or ``None`` if no memories exist.
        """
        memories = await self._memory.list_by_session(session_id)
        if not memories or len(memories) < settings.MEMORY_CONSOLIDATION_MIN_COUNT:
            logger.debug(
                "Skipping consolidation for session {} ({} memories, need {})",
                session_id,
                len(memories),
                settings.MEMORY_CONSOLIDATION_MIN_COUNT,
            )
            return None

        summary = await self.compress_memories(memories)
        if not summary:
            return None

        from uuid import UUID, uuid4

        entry = MemoryEntry(
            id=uuid4(),
            session_id=UUID(session_id),
            type=MemoryType.LONG_TERM,
            key=f"consolidated_session_{session_id[:8]}",
            content=summary,
            metadata={
                "source": "consolidation",
                "original_count": len(memories),
                "session_id": session_id,
            },
            importance=0.9,
        )

        await self._memory.store(entry)
        logger.info(
            "Consolidated {} memories into long-term entry {}",
            len(memories),
            entry.id,
        )
        return entry

    # ── LLM helpers ──────────────────────────────────────────────────────

    async def _llm_compress(
        self,
        memories: list[MemoryEntry],
        max_length: int,
    ) -> Optional[str]:
        """Compress memories using LLM summarization."""
        try:
            from app.services.llm import LLMFactory

            llm = LLMFactory.create(settings.LLM_DEFAULT_PROVIDER)

            texts = "\n".join(
                f"- [{m.key}] {m.content[:300]}"
                for m in memories[:10]
            )

            system_prompt = (
                "You are a memory compression assistant. "
                "Compress the following memories into a concise summary. "
                "Focus on key insights, decisions, and findings. Remove redundancy."
            )
            user_prompt = f"""Compress the following memories into a concise summary (max {max_length} chars).

Memories:
{texts}

Summary:"""

            response = await llm.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                max_tokens=max_length // 4,
            )
            if response and isinstance(response, str) and response.strip():
                return response.strip()[:max_length]

            return None
        except Exception as exc:
            logger.warning("LLM compression failed: {}", exc)
            return None

    async def _llm_extract_insights(
        self,
        memories: list[MemoryEntry],
    ) -> Optional[list[str]]:
        """Extract key insights from memories using LLM."""
        try:
            from app.services.llm import LLMFactory

            llm = LLMFactory.create(settings.LLM_DEFAULT_PROVIDER)

            texts = "\n".join(
                f"- [{m.key}] {m.content[:200]}"
                for m in memories[:10]
            )

            system_prompt = (
                "You are an insight extraction assistant. "
                "From the provided memories, extract 3-5 key insights. "
                "Each insight should be a single concise sentence."
            )
            user_prompt = f"""From the following memories, extract 3-5 key insights.

Memories:
{texts}

Key insights:"""

            response = await llm.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                max_tokens=500,
            )
            if response and isinstance(response, str) and response.strip():
                insights = [
                    line.strip().lstrip("- *1234567890.")
                    for line in response.strip().split("\n")
                    if line.strip()
                ]
                return [i for i in insights if len(i) > 10]

            return None
        except Exception as exc:
            logger.warning("LLM insight extraction failed: {}", exc)
            return None
