from __future__ import annotations

import asyncio
from typing import Any, AsyncGenerator, Optional
from uuid import UUID

from langgraph.graph.state import CompiledStateGraph
from loguru import logger

from app.services.orchestrator.graph import DeliberationState

# ── Module-level lazy singletons ──────────────────────────────────────────────

_memory_redis: Optional[Any] = None
_memory_qdrant: Optional[Any] = None
_memory_service: Optional[Any] = None


async def _get_memory_service() -> Optional[Any]:
    """Lazy-init MemoryService singleton (avoids per-call connection overhead)."""
    global _memory_redis, _memory_qdrant, _memory_service
    if _memory_service is None:
        try:
            from app.services.cache.redis_manager import RedisManager
            from app.services.memory.memory_service import MemoryService
            from app.services.vector.qdrant_manager import QdrantManager

            _memory_redis = RedisManager()
            await _memory_redis.init()
            _memory_qdrant = QdrantManager()
            await _memory_qdrant.init()
            _memory_service = MemoryService(_memory_redis, _memory_qdrant)
        except Exception:
            return None
    return _memory_service


class DeliberationRunner:
    """Mengeksekusi deliberation graph untuk satu sesi dengan event streaming opsional.

    Parameters
    ----------
    session_id:
        UUID unik untuk sesi deliberasi ini.
    config:
        Dictionary konfigurasi (``max_iterations``, dll).
    """

    def __init__(self, session_id: UUID, config: Optional[dict[str, Any]] = None) -> None:
        self.session_id = session_id
        self.config = config or {}
        self.graph: CompiledStateGraph = build_deliberation_graph()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def run(self, user_prompt: str) -> dict[str, Any]:
        """Jalankan pipeline deliberasi penuh dan kembalikan ``final_output``.

        Parameters
        ----------
        user_prompt:
            Prompt awal dari user.

        Returns
        -------
        dict
            ``final_output`` hasil deliberasi, atau dict kosong bila gagal.
        """
        initial_state = self._build_initial_state(user_prompt)

        # Inject memory context from previous sessions if available
        try:
            memory_svc = await _get_memory_service()
            if memory_svc is not None:
                context = await memory_svc.get_context_for_session(
                    str(self.session_id), user_prompt
                )
                if context:
                    initial_state["memory_context"] = context
        except Exception:
            pass

        try:
            final_state: DeliberationState = await self.graph.ainvoke(initial_state)
            logger.info(
                "Deliberation completed | session_id={} | status={} | iterations={}",
                self.session_id,
                final_state.get("status"),
                final_state.get("iteration_count"),
            )

            # Store session results in memory if completed successfully
            if final_state.get("status") == "completed":
                try:
                    memory_svc = await _get_memory_service()
                    if memory_svc is not None:
                        ideas = (
                            final_state.get("normalized_ideas", [])
                            or final_state.get("ideas", [])
                        )
                        final_output = final_state.get("final_output")
                        await memory_svc.store_session_results(
                            str(self.session_id), ideas, final_output
                        )
                except Exception:
                    pass

            return final_state.get("final_output", {})
        except Exception as exc:
            logger.error(
                "Deliberation failed | session_id={} | error={}",
                self.session_id,
                str(exc),
            )
            return {
                "error": str(exc),
                "session_id": str(self.session_id),
                "status": "failed",
            }

    async def run_stream(self, user_prompt: str) -> AsyncGenerator[dict[str, Any], None]:
        """Jalankan pipeline dengan event streaming.

        Untuk setiap perubahan state / event yang terjadi, yield dict
        sehingga consumer (WebSocket / REST) bisa mengirimkannya
        secara real-time ke frontend.

        Parameters
        ----------
        user_prompt:
            Prompt awal dari user.

        Yields
        ------
        dict
            Event dict dengan field ``type``, ``stage``, ``timestamp``, dll.
        """
        initial_state = self._build_initial_state(user_prompt)

        try:
            # LangGraph async streaming — setiap update node akan di-yield
            async for event in self.graph.astream_events(initial_state, version="v1"):
                # Filter hanya event yang relevan untuk frontend
                if self._should_yield(event):
                    yield self._normalize_event(event)
        except Exception as exc:
            logger.error(
                "Stream error | session_id={} | error={}",
                self.session_id,
                str(exc),
            )
            yield {
                "type": "error",
                "stage": "runner",
                "timestamp": __import__("datetime").datetime.utcnow().isoformat(),
                "error": str(exc),
            }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _build_initial_state(self, user_prompt: str) -> DeliberationState:
        return {
            "session_id": self.session_id,
            "user_prompt": user_prompt,
            "iteration_count": 0,
            "max_iterations": self.config.get("max_iterations", 3),
            "problem_understanding": None,
            "task_decomposition": None,
            "ideas": [],
            "normalized_ideas": [],
            "duplicates": [],
            "clusters": [],
            "rankings": [],
            "cross_reviews": [],
            "reflection_result": None,
            "fusions": [],
            "candidates": [],
            "judgment": None,
            "final_output": None,
            "current_stage": "pending",
            "error": None,
            "status": "running",
            "events": [],
        }

    @staticmethod
    def _should_yield(event: dict[str, Any]) -> bool:
        """Hanya yield event yang berguna bagi frontend."""
        event_type = event.get("type", "")
        # on_chain_start, on_chain_end bersifat internal
        if event_type in ("on_chain_start", "on_chain_end", "on_chain_stream"):
            return False
        return True

    @staticmethod
    def _normalize_event(raw: dict[str, Any]) -> dict[str, Any]:
        """Normalisasi format event untuk konsistensi output."""
        return {
            "type": raw.get("type", "unknown"),
            "stage": raw.get("name", raw.get("tags", [None])[0]) if raw.get("tags") else "unknown",
            "timestamp": __import__("datetime").datetime.utcnow().isoformat(),
            "data": raw.get("data", {}),
        }


def build_deliberation_graph() -> CompiledStateGraph:
    """Factory function — convenience alias."""
    from app.services.orchestrator.graph import build_deliberation_graph as _build

    return _build()
