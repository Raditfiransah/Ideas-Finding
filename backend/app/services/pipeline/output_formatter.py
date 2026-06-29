"""
Output Formatter — aggregates all deliberation results into the
``FinalOutputResponse`` schema.

This is a pure structural formatter — no LLM calls are made.
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

from loguru import logger


class OutputFormatter:
    """Formats all deliberation stage outputs into a single
    ``FinalOutputResponse``-compatible dictionary."""

    # Default implementation phases used when judgment details are sparse
    _DEFAULT_PHASES: list[dict[str, Any]] = [
        {
            "name": "Discovery & Requirements",
            "description": (
                "Gather detailed requirements, define success criteria, "
                "and map out constraints and dependencies."
            ),
            "order": 1,
            "duration_days": 14,
            "dependencies": [],
        },
        {
            "name": "Design & Architecture",
            "description": (
                "Design system architecture, select technology stack, "
                "and create detailed implementation plans."
            ),
            "order": 2,
            "duration_days": 21,
            "dependencies": ["Discovery & Requirements"],
        },
        {
            "name": "Core Implementation",
            "description": (
                "Build the core solution components, implement critical "
                "features, and integrate with existing systems."
            ),
            "order": 3,
            "duration_days": 30,
            "dependencies": ["Design & Architecture"],
        },
        {
            "name": "Testing & Validation",
            "description": (
                "Comprehensive testing including unit, integration, "
                "performance, and user acceptance testing."
            ),
            "order": 4,
            "duration_days": 14,
            "dependencies": ["Core Implementation"],
        },
        {
            "name": "Deployment & Monitoring",
            "description": (
                "Deploy to production, set up monitoring and alerting, "
                "and establish feedback loops for continuous improvement."
            ),
            "order": 5,
            "duration_days": 10,
            "dependencies": ["Testing & Validation"],
        },
    ]

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def format_final_output(
        self,
        session_id: str,
        user_prompt: str,
        judgment: dict[str, Any],
        candidates: list[dict[str, Any]],
        fusions: list[dict[str, Any]],
        ideas: list[dict[str, Any]],
        clusters: list[dict[str, Any]],
        rankings: list[dict[str, Any]],
        cross_reviews: list[dict[str, Any]],
        reflection_result: dict[str, Any],
        problem_understanding: dict[str, Any],
        task_decomposition: dict[str, Any],
        iteration_count: int = 1,
        agents_involved: Optional[list[str]] = None,
        start_time: Optional[datetime] = None,
    ) -> dict[str, Any]:
        """Format all deliberation data into a ``FinalOutputResponse`` dict.

        Parameters
        ----------
        session_id:
            Unique session identifier.
        user_prompt:
            Original user prompt that started the deliberation.
        judgment:
            Output from ``JudgeService.evaluate_candidates``.
        candidates:
            List of candidate solution dicts.
        fusions:
            List of fusion operation results.
        ideas:
            List of generated ideas (normalised).
        clusters:
            List of idea clusters.
        rankings:
            List of ranked idea scores.
        cross_reviews:
            List of peer-review results.
        reflection_result:
            Output from the reflection stage.
        problem_understanding:
            Output from the problem-understanding stage.
        task_decomposition:
            Output from the task-decomposition stage.
        iteration_count:
            Number of deliberation iterations executed.
        agents_involved:
            List of agent identifiers that participated.
        start_time:
            When the deliberation started (for duration calculation).
            If ``None``, duration is estimated from iteration count.

        Returns
        -------
        dict
            A dictionary that conforms to the ``FinalOutputResponse`` schema.
        """
        agents = agents_involved or self._extract_agents(ideas, candidates)
        total_ideas = len(ideas)
        avg_confidence = self._average_confidence(judgment, candidates, rankings)
        duration = self._calculate_duration(start_time, iteration_count)

        selected_id = judgment.get("selected_candidate_id", "")
        selected_candidate = next(
            (c for c in candidates if c.get("candidate_id") == selected_id),
            candidates[0] if candidates else {},
        )

        title = self._build_title(selected_candidate, user_prompt)
        summary = self._build_executive_summary(
            user_prompt=user_prompt,
            judgment=judgment,
            candidates=candidates,
            selected_candidate=selected_candidate,
            total_ideas=total_ideas,
            iteration_count=iteration_count,
            total_agents=len(agents),
        )
        solution = self._build_solution_description(
            selected_candidate,
            fusions,
            candidates,
        )
        implementation_phases = self._build_implementation_phases(
            judgment,
            selected_candidate,
        )
        risks = self._build_risks(ideas, judgment, selected_candidate)
        alternatives = self._build_alternatives(candidates, judgment)

        metadata = {
            "total_agents": len(agents),
            "total_ideas_generated": total_ideas,
            "total_iterations": iteration_count,
            "consensus_method": judgment.get("decision_type", "best_solution"),
            "average_confidence": round(avg_confidence, 4),
            "duration_seconds": duration,
        }

        # Prefer judgment reason as the core justification
        reason = judgment.get("reason", "")
        if not reason:
            reason = f"Candidate {selected_id} was selected as the best solution."

        result: dict[str, Any] = {
            "id": str(uuid4()),
            "session_id": session_id,
            "title": title,
            "summary": summary,
            "solution": solution,
            "implementation_phases": implementation_phases,
            "risks": risks,
            "alternatives": alternatives,
            "metadata": metadata,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        logger.info(
            "Final output formatted | session={} | title={!r:.60} | "
            "selected={} | agents={} | ideas={} | iterations={}",
            session_id,
            title,
            selected_id,
            len(agents),
            total_ideas,
            iteration_count,
        )

        return result

    # ------------------------------------------------------------------
    # Summary builder
    # ------------------------------------------------------------------

    def _build_executive_summary(
        self,
        user_prompt: str,
        judgment: dict[str, Any],
        candidates: list[dict[str, Any]],
        selected_candidate: dict[str, Any],
        total_ideas: int,
        iteration_count: int,
        total_agents: int,
    ) -> str:
        """Generate a concise executive summary of the deliberation outcome."""
        selected_id = judgment.get("selected_candidate_id", "")
        selected_title = selected_candidate.get("title", "Selected Solution")
        confidence = judgment.get("confidence", 0.0)
        reason = judgment.get("reason", "")

        summary = (
            f"After a deliberative process involving {total_agents} expert agents "
            f"generating {total_ideas} ideas across {iteration_count} iteration(s), "
            f"the panel selected **{selected_title}** "
            f"(candidate **{selected_id}**) "
            f"with a confidence score of {confidence:.2f}."
        )

        if reason:
            summary += f" {reason}"

        alternative_count = len(judgment.get("alternative_solutions_considered", []))
        if alternative_count:
            summary += (
                f" {alternative_count} alternative solution(s) were considered "
                f"and evaluated before arriving at this decision."
            )

        return summary

    # ------------------------------------------------------------------
    # Title builder
    # ------------------------------------------------------------------

    @staticmethod
    def _build_title(
        selected_candidate: dict[str, Any],
        user_prompt: str,
    ) -> str:
        """Derive a title from the selected solution or the user prompt."""
        title = selected_candidate.get("title", "").strip()
        if title:
            return title
        # Fall back to a truncated version of the user prompt
        max_len = 80
        truncated = user_prompt.strip()[:max_len]
        if len(user_prompt.strip()) > max_len:
            truncated += "…"
        return truncated or "Deliberation Result"

    # ------------------------------------------------------------------
    # Solution description
    # ------------------------------------------------------------------

    def _build_solution_description(
        self,
        selected_candidate: dict[str, Any],
        fusions: list[dict[str, Any]],
        candidates: list[dict[str, Any]],
    ) -> str:
        """Build a detailed solution description paragraph."""
        title = selected_candidate.get("title", "Selected Solution")
        strengths = selected_candidate.get("strengths", [])
        weaknesses = selected_candidate.get("weaknesses", [])

        lines: list[str] = [
            f"## {title}",
            "",
        ]

        description = selected_candidate.get("description") or selected_candidate.get(
            "content", ""
        )
        if description:
            lines.append(description)
            lines.append("")

        if strengths:
            lines.append("**Key Strengths:**")
            lines.extend(f"- {s}" for s in strengths)
            lines.append("")

        if weaknesses:
            lines.append("**Known Limitations:**")
            lines.extend(f"- {w}" for w in weaknesses)
            lines.append("")

        # Reference source fusion(s)
        related_fusions = [
            f
            for f in fusions
            if title.lower() in (f.get("title", "") or "").lower()
            or any(
                cid in f.get("source_ideas", [])
                for cid in [c.get("candidate_id", "") for c in candidates]
            )
        ]

        if related_fusions:
            lines.append("**Derived From:**")
            for f in related_fusions:
                lines.append(f"- {f.get('title', '')}: {f.get('description', '')[:200]}")
            lines.append("")

        tradeoffs = selected_candidate.get("tradeoffs", [])
        if tradeoffs:
            lines.append("**Key Tradeoffs:**")
            lines.extend(f"- {t}" for t in tradeoffs)
            lines.append("")

        return "\n".join(lines).strip()

    # ------------------------------------------------------------------
    # Implementation phases
    # ------------------------------------------------------------------

    def _build_implementation_phases(
        self,
        judgment: dict[str, Any],
        selected_candidate: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Generate 4-5 implementation phases from the selected solution."""
        # If the candidate already has phases, use them
        candidate_phases = selected_candidate.get("implementation_phases")
        if candidate_phases and isinstance(candidate_phases, list) and len(candidate_phases) >= 3:
            return self._normalize_phases(candidate_phases)

        # Otherwise build phases from strengths/weaknesses
        strengths = selected_candidate.get("strengths", [])
        weaknesses = selected_candidate.get("weaknesses", [])

        phases = list(self._DEFAULT_PHASES)  # shallow copy

        if strengths or weaknesses:
            # Inject a custom phase addressing the top weakness
            if weaknesses:
                first_weakness = weaknesses[0]
                phases.insert(
                    2,
                    {
                        "name": f"Address: {_truncate(first_weakness, 50)}",
                        "description": (
                            f"Mitigate the identified limitation: {first_weakness}. "
                            "Develop targeted solutions and validate through prototyping."
                        ),
                        "order": 2,
                        "duration_days": 14,
                        "dependencies": ["Discovery & Requirements"],
                    },
                )
                # Re-number orders
                for i, phase in enumerate(phases, start=1):
                    phase["order"] = i
                # Keep at most 5 phases
                phases = phases[:5]

        return phases

    # ------------------------------------------------------------------
    # Risks
    # ------------------------------------------------------------------

    def _build_risks(
        self,
        ideas: list[dict[str, Any]],
        judgment: dict[str, Any],
        selected_candidate: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Aggregate risks from ideas, the selected candidate, and judgment weaknesses."""
        seen: set[str] = set()
        risks: list[dict[str, Any]] = []

        def _add(description: str, severity: float, mitigation: Optional[str] = None) -> None:
            key = description.strip().lower()[:100]
            if key and key not in seen:
                seen.add(key)
                risks.append({
                    "description": description,
                    "severity": max(0.0, min(1.0, severity)),
                    "mitigation": mitigation,
                })

        # Risks from ideas with highest scores
        top_ideas = sorted(
            ideas,
            key=lambda i: (i.get("score", 0.0) or 0.0),
            reverse=True,
        )[:5]
        for idea in top_ideas:
            for risk in idea.get("risks", []):
                if isinstance(risk, dict):
                    _add(
                        description=risk.get("description", "Unspecified risk"),
                        severity=risk.get("severity", 0.5),
                        mitigation=risk.get("mitigation"),
                    )

        # Weaknesses from judgment / selected candidate → treat as risks
        for weakness in judgment.get("weaknesses", []):
            _add(
                description=f"Limitation: {weakness}",
                severity=0.6,
                mitigation="Address through iterative refinement and additional validation.",
            )

        for weakness in selected_candidate.get("weaknesses", []):
            _add(
                description=f"Known limitation: {weakness}",
                severity=0.6,
                mitigation="Mitigate via the implementation plan's dedicated phase.",
            )

        # If still empty, add a generic risk
        if not risks:
            _add(
                description="Incomplete or insufficient data for validation.",
                severity=0.5,
                mitigation="Collect additional data and perform iterative validation.",
            )

        return risks[:6]  # cap at 6 risks

    # ------------------------------------------------------------------
    # Alternatives
    # ------------------------------------------------------------------

    def _build_alternatives(
        self,
        candidates: list[dict[str, Any]],
        judgment: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Build alternative solutions from non-selected candidates."""
        selected_id = judgment.get("selected_candidate_id", "")
        alternatives: list[dict[str, Any]] = []

        for candidate in candidates:
            if candidate.get("candidate_id") == selected_id:
                continue

            pros = candidate.get("strengths", [])
            cons = candidate.get("weaknesses", [])
            title = candidate.get("title", "Alternative Solution")
            description = candidate.get("description") or candidate.get("content", "")

            alternatives.append({
                "description": f"{title}: {description}" if description else title,
                "pros": pros if isinstance(pros, list) else [],
                "cons": cons if isinstance(cons, list) else [],
                "dismissal_reason": (
                    f"The panel selected {selected_id} instead, as it offered "
                    "a better overall balance across evaluation criteria."
                ),
            })

        return alternatives

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _extract_agents(
        ideas: list[dict[str, Any]],
        candidates: list[dict[str, Any]],
    ) -> list[str]:
        """Extract unique agent identifiers from ideas and candidates."""
        agents: set[str] = set()
        for idea in ideas:
            agent = idea.get("agent_type") or idea.get("source_agent_id")
            if agent:
                agents.add(str(agent))
        # Also check candidate source info
        for candidate in candidates:
            agent = candidate.get("source_agent_id")
            if agent:
                agents.add(str(agent))
        return sorted(agents) if agents else ["Unknown"]

    @staticmethod
    def _average_confidence(
        judgment: dict[str, Any],
        candidates: list[dict[str, Any]],
        rankings: list[dict[str, Any]],
    ) -> float:
        """Compute average confidence across judgment, candidates, and rankings."""
        values: list[float] = []

        # Judgment confidence
        jc = judgment.get("confidence")
        if isinstance(jc, (int, float)):
            values.append(float(jc))

        # Candidate confidences
        for c in candidates:
            cc = c.get("confidence")
            if isinstance(cc, (int, float)):
                values.append(float(cc))

        # Ranking scores (final_score)
        for r in rankings:
            rs = r.get("final_score")
            if isinstance(rs, (int, float)):
                values.append(float(rs))

        if not values:
            return 0.0
        return sum(values) / len(values)

    @staticmethod
    def _calculate_duration(
        start_time: Optional[datetime],
        iteration_count: int,
    ) -> float:
        """Calculate deliberation duration in seconds.

        If a real ``start_time`` is provided, compute elapsed wall-clock time.
        Otherwise estimate: 45 s baseline + 20 s per iteration.
        """
        if start_time is not None:
            elapsed = (datetime.now(timezone.utc) - start_time).total_seconds()
            return max(0.0, elapsed)
        # Estimate based on typical iteration timing
        return float(45 + iteration_count * 20)

    @staticmethod
    def _normalize_phases(phases: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Ensure each phase dict has the required fields."""
        normalized: list[dict[str, Any]] = []
        for i, phase in enumerate(phases, start=1):
            normalized.append({
                "name": str(phase.get("name", f"Phase {i}")),
                "description": str(phase.get("description", "")),
                "order": int(phase.get("order", i)),
                "duration_days": phase.get("duration_days"),
                "dependencies": list(phase.get("dependencies", [])),
            })
        return normalized


def _truncate(text: str, max_len: int) -> str:
    """Truncate text to *max_len* characters, appending ``…`` if needed."""
    text = text.strip()
    if len(text) <= max_len:
        return text
    return text[: max_len - 1] + "…"
