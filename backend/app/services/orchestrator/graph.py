from __future__ import annotations

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from langgraph.graph import END, StateGraph
from typing_extensions import TypedDict


class DeliberationState(TypedDict):
    """Global state yang di-pass antar node dalam graph.

    Setiap field menyimpan output dari stage terkait.
    Field ``events`` digunakan untuk WebSocket broadcast secara real-time.
    """

    # ── Session metadata ──────────────────────────────────────────────
    session_id: UUID
    user_prompt: str
    iteration_count: int
    max_iterations: int

    # ── Stage outputs ─────────────────────────────────────────────────
    problem_understanding: Optional[dict[str, Any]]
    task_decomposition: Optional[dict[str, Any]]
    ideas: list[dict[str, Any]]
    normalized_ideas: list[dict[str, Any]]
    duplicates: list[dict[str, Any]]
    clusters: list[dict[str, Any]]
    rankings: list[dict[str, Any]]
    cross_reviews: list[dict[str, Any]]
    reflection_result: Optional[dict[str, Any]]
    fusions: list[dict[str, Any]]
    candidates: list[dict[str, Any]]
    judgment: Optional[dict[str, Any]]
    final_output: Optional[dict[str, Any]]

    # ── Control & observability ───────────────────────────────────────
    current_stage: str
    error: Optional[str]
    status: str  # pending | running | completed | failed
    events: list[dict[str, Any]]


def build_deliberation_graph() -> StateGraph:
    """Construct the compiled LangGraph :class:`StateGraph` for the ADE pipeline.

    The graph follows the engineering design:

        problem_understanding
            → task_decomposition
            → idea_generation
            → normalization
            → duplicate_detection
            → clustering
            → ranking
            → cross_review
            → reflection
                ├── (needs_revision) → cross_review    ← loop
                └── (ready_for_fusion) → fusion
            → consensus
            → judge
            → final_output
            → END
    """
    from app.services.orchestrator.conditions import reflection_condition
    from app.services.orchestrator.nodes import (
        clustering_node,
        consensus_node,
        cross_review_node,
        duplicate_detection_node,
        final_output_node,
        fusion_node,
        idea_generation_node,
        judge_node,
        normalization_node,
        problem_understanding_node,
        ranking_node,
        reflection_node,
        task_decomposition_node,
    )

    workflow = StateGraph(DeliberationState)

    # ── Register nodes ────────────────────────────────────────────────
    workflow.add_node("problem_understanding", problem_understanding_node)
    workflow.add_node("task_decomposition", task_decomposition_node)
    workflow.add_node("idea_generation", idea_generation_node)
    workflow.add_node("normalization", normalization_node)
    workflow.add_node("duplicate_detection", duplicate_detection_node)
    workflow.add_node("clustering", clustering_node)
    workflow.add_node("ranking", ranking_node)
    workflow.add_node("cross_review", cross_review_node)
    workflow.add_node("reflection", reflection_node)
    workflow.add_node("fusion", fusion_node)
    workflow.add_node("consensus", consensus_node)
    workflow.add_node("judge", judge_node)
    workflow.add_node("final_output", final_output_node)

    # ── Linear edges ──────────────────────────────────────────────────
    workflow.add_edge("problem_understanding", "task_decomposition")
    workflow.add_edge("task_decomposition", "idea_generation")
    workflow.add_edge("idea_generation", "normalization")
    workflow.add_edge("normalization", "duplicate_detection")
    workflow.add_edge("duplicate_detection", "clustering")
    workflow.add_edge("clustering", "ranking")
    workflow.add_edge("ranking", "cross_review")
    workflow.add_edge("cross_review", "reflection")

    # ── Conditional edge: reflection → revise | proceed ───────────────
    workflow.add_conditional_edges(
        "reflection",
        reflection_condition,
        {
            "revise": "cross_review",
            "proceed": "fusion",
        },
    )

    workflow.add_edge("fusion", "consensus")
    workflow.add_edge("consensus", "judge")
    workflow.add_edge("judge", "final_output")
    workflow.add_edge("final_output", END)

    workflow.set_entry_point("problem_understanding")

    return workflow.compile()
