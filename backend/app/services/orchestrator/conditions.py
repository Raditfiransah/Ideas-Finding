from __future__ import annotations

from app.services.orchestrator.graph import DeliberationState


def reflection_condition(state: DeliberationState) -> str:
    """Decide whether to iterate or proceed based on reflection result.

    Returns
    -------
    str
        ``"revise"``  → send graph back to ``cross_review`` for another pass.
        ``"proceed"`` → let graph continue to ``fusion``.
    """
    reflection = state.get("reflection_result") or {}
    status = reflection.get("status", "ready_for_fusion")

    if status == "needs_revision":
        new_count = state.get("iteration_count", 0) + 1
        if new_count >= state.get("max_iterations", 3):
            return "proceed"  # force proceed after max iterations
        return "revise"

    return "proceed"
