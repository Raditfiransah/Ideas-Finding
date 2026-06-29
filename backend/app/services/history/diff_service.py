"""
Diff/comparison service for session snapshots and deliberation runs.

Compares snapshots to identify changes in ideas, status, and metrics
across different points in time or across different sessions.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from loguru import logger


class DiffService:
    """Compares session snapshots to identify changes.

    Usage::

        svc = DiffService()
        diff = await svc.compare_snapshots(snapshot_a, snapshot_b)
        comparison = await svc.compare_sessions(session_a_state, session_b_state)
    """

    async def compare_snapshots(
        self,
        snapshot_a: dict[str, Any],
        snapshot_b: dict[str, Any],
    ) -> dict[str, Any]:
        """Compare two snapshots and return the differences.

        Args:
            snapshot_a: Earlier (or base) snapshot.
            snapshot_b: Later snapshot to compare against.

        Returns:
            Dict with keys:
                - ``status_changed``: bool
                - ``status_from`` / ``status_to``: str
                - ``ideas_added``: list of idea IDs
                - ``ideas_removed``: list of idea IDs
                - ``ideas_changed``: list of idea IDs with score/stage changes
                - ``stages_completed``: list of new stages completed
                - ``iteration_diff``: int
                - ``duration_seconds``: float
                - ``summary``: human-readable change summary
        """
        state_a = snapshot_a.get("state", {})
        state_b = snapshot_b.get("state", {})

        # Status
        status_a = state_a.get("status", "unknown")
        status_b = state_b.get("status", "unknown")

        # Ideas
        ideas_a = self._extract_idea_ids(state_a)
        ideas_b = self._extract_idea_ids(state_b)
        added = list(ideas_b - ideas_a)
        removed = list(ideas_a - ideas_b)

        # Ideas that changed (present in both but different scores)
        changed = []
        common = ideas_a & ideas_b
        for idea_id in common:
            score_a = self._find_idea_score(state_a, idea_id)
            score_b = self._find_idea_score(state_b, idea_id)
            if score_a != score_b:
                changed.append(idea_id)

        # Stages
        stages_a = set(state_a.get("stages", {}).keys()) or set()
        stages_b = set(state_b.get("stages", {}).keys()) or set()

        # Iterations
        iter_a = state_a.get("iteration_count", 0)
        iter_b = state_b.get("iteration_count", 0)

        # Duration
        ts_a = snapshot_a.get("timestamp", "")
        ts_b = snapshot_b.get("timestamp", "")
        duration = 0.0
        if ts_a and ts_b:
            try:
                dt_a = datetime.fromisoformat(ts_a)
                dt_b = datetime.fromisoformat(ts_b)
                duration = (dt_b - dt_a).total_seconds()
            except (ValueError, TypeError):
                pass

        result = {
            "status_changed": status_a != status_b,
            "status_from": status_a,
            "status_to": status_b,
            "ideas_added": added,
            "ideas_removed": removed,
            "ideas_changed": changed,
            "stages_completed": list(stages_b - stages_a),
            "iteration_diff": iter_b - iter_a,
            "duration_seconds": duration,
            "summary": self._build_summary(
                status_a, status_b, len(added), len(removed),
                len(changed), len(stages_b - stages_a),
                iter_b - iter_a, duration,
            ),
        }
        return result

    async def compare_sessions(
        self,
        session_a_state: dict[str, Any],
        session_b_state: dict[str, Any],
    ) -> dict[str, Any]:
        """Compare final states of two different sessions.

        Args:
            session_a_state: Final state of session A.
            session_b_state: Final state of session B.

        Returns:
            Dict with comparison metrics.
        """
        ideas_a = self._extract_idea_ids(session_a_state)
        ideas_b = self._extract_idea_ids(session_b_state)

        # Idea content overlap
        common_ideas = ideas_a & ideas_b

        return {
            "session_a_id": session_a_state.get("session_id", ""),
            "session_b_id": session_b_state.get("session_id", ""),
            "ideas_count_a": len(ideas_a),
            "ideas_count_b": len(ideas_b),
            "common_ideas": len(common_ideas),
            "overlap_ratio": len(common_ideas) / max(len(ideas_a | ideas_b), 1),
            "iterations_a": session_a_state.get("iteration_count", 0),
            "iterations_b": session_b_state.get("iteration_count", 0),
            "final_output_a": session_a_state.get("final_output"),
            "final_output_b": session_b_state.get("final_output"),
        }

    # ── Helpers ──────────────────────────────────────────────────────────

    def _extract_idea_ids(self, state: dict[str, Any]) -> set[str]:
        """Extract set of idea IDs from state dict.

        Handles multiple possible key names: ideas, normalized_ideas, candidates.
        """
        ids: set[str] = set()
        for key in ("ideas", "normalized_ideas", "candidates"):
            items = state.get(key, []) or []
            for item in items:
                if isinstance(item, dict):
                    iid = item.get("id") or item.get("idea_id")
                    if iid:
                        ids.add(str(iid))
        return ids

    def _find_idea_score(
        self,
        state: dict[str, Any],
        idea_id: str,
    ) -> Optional[float]:
        """Find a specific idea's score in the state."""
        for key in ("ideas", "normalized_ideas", "candidates", "rankings"):
            items = state.get(key, []) or []
            for item in items:
                if isinstance(item, dict):
                    iid = str(item.get("id") or item.get("idea_id") or "")
                    if iid == idea_id:
                        return item.get("score") or item.get("confidence")
        return None

    def _build_summary(
        self,
        status_from: str,
        status_to: str,
        added: int,
        removed: int,
        changed: int,
        new_stages: int,
        iter_diff: int,
        duration: float,
    ) -> str:
        """Generate a human-readable summary of changes."""
        parts = [f"Status: {status_from} → {status_to}"]
        if added:
            parts.append(f"{added} ideas added")
        if removed:
            parts.append(f"{removed} ideas removed")
        if changed:
            parts.append(f"{changed} ideas changed")
        if new_stages:
            parts.append(f"{new_stages} new stages completed")
        if iter_diff:
            parts.append(f"{iter_diff:+d} iterations")
        if duration:
            parts.append(f"{duration:.1f}s elapsed")
        return ", ".join(parts) if len(parts) > 1 else parts[0]
