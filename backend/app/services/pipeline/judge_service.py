"""
Judge Service — LLM-based evaluation and selection of the best solution
from a list of candidates.

Strategy:
    1. Score each candidate on 5 criteria (feasibility, impact, innovation,
       scalability, cost_efficiency) via LLM.
    2. Select the best candidate via LLM.
    3. If LLM calls fail, fall back to confidence-based selection.
"""

from __future__ import annotations

import json
import re
from typing import Any, Optional

from loguru import logger

from app.core.config import settings
from app.services.llm import LLMFactory

CRITERIA = ["feasibility", "impact", "innovation", "scalability", "cost_efficiency"]

# ── Helpers ────────────────────────────────────────────────────────────────────


def _parse_json(text: str) -> Optional[dict[str, Any]]:
    """Robustly parse a JSON object from *text*.

    Handles plain JSON, markdown fences (`````json … `````), and trailing
    content after the JSON block.
    """
    # Try extracting content inside markdown code fences first
    match = re.search(
        r"```(?:json)?\s*\n?(.*?)\n?```",
        text,
        re.DOTALL,
    )
    if match:
        text = match.group(1).strip()

    # Find the first `{` and last `}`
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        logger.warning("No JSON object found in LLM response: {!r}", text[:200])
        return None

    raw = text[start : end + 1]
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        logger.warning("Failed to parse JSON from LLM response: {}", exc)
        return None


# ── Service ────────────────────────────────────────────────────────────────────


class JudgeService:
    """LLM-powered evaluator that scores and selects the best candidate."""

    def __init__(self) -> None:
        self.llm = LLMFactory.create(settings.LLM_DEFAULT_PROVIDER)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def evaluate_candidates(self, candidates: list[dict[str, Any]]) -> dict[str, Any]:
        """Evaluate all candidates and select the best solution.

        Parameters
        ----------
        candidates:
            List of candidate dicts. Each must contain at minimum:
            ``candidate_id``, ``title``, ``strengths``, ``weaknesses``.

        Returns
        -------
        dict with keys:
            selected_candidate_id, decision_type, reason, strengths,
            weaknesses, confidence, alternative_solutions_considered,
            criterion_scores
        """
        if not candidates:
            logger.error("evaluate_candidates called with empty candidates list")
            return self._empty_result()

        if len(candidates) == 1:
            single = candidates[0]
            logger.info(
                "Only 1 candidate ({}) — skipping LLM, selecting directly",
                single.get("candidate_id", "unknown"),
            )
            return {
                "selected_candidate_id": single.get("candidate_id", ""),
                "decision_type": "best_solution",
                "reason": "Single candidate — automatically selected.",
                "strengths": single.get("strengths", []),
                "weaknesses": single.get("weaknesses", []),
                "confidence": single.get("confidence", 0.5),
                "alternative_solutions_considered": [],
                "criterion_scores": {
                    single.get("candidate_id", ""): {
                        c: 0.5 for c in CRITERIA
                    }
                },
            }

        # ── Phase 1: Score each candidate ──────────────────────────────
        logger.info("Scoring {} candidates via LLM…", len(candidates))
        scored: list[dict[str, Any]] = []
        for candidate in candidates:
            score_result = await self._llm_score_candidate(candidate)
            scored.append(score_result or self._fallback_score(candidate))

        log_scores(scored)

        # ── Phase 2: Select best ───────────────────────────────────────
        logger.info("Selecting best candidate via LLM…")
        selection = await self._llm_select_best(scored)

        if selection is None:
            logger.warning("LLM selection failed — falling back to confidence-based selection")
            selection = self._fallback_select(candidates)

        # ── Build criterion_scores map ────────────────────────────────
        criterion_scores: dict[str, dict[str, float]] = {}
        for s in scored:
            cid = s.get("candidate_id", "")
            criterion_scores[cid] = {
                c: s.get("criterion_scores", {}).get(c, 0.5) for c in CRITERIA
            }

        selected_id = selection.get("selected_candidate_id", "")
        selected = next(
            (c for c in candidates if c.get("candidate_id") == selected_id),
            candidates[0],
        )

        alternatives = [
            c.get("candidate_id", "")
            for c in candidates
            if c.get("candidate_id") != selected_id
        ]

        result: dict[str, Any] = {
            "selected_candidate_id": selected_id,
            "decision_type": "best_solution",
            "reason": selection.get("reason", "Selected by judge evaluation."),
            "strengths": selected.get("strengths", []),
            "weaknesses": selected.get("weaknesses", []),
            "confidence": selection.get("confidence", selected.get("confidence", 0.5)),
            "alternative_solutions_considered": alternatives,
            "criterion_scores": criterion_scores,
        }

        logger.info(
            "Judge selected candidate {} (confidence={})",
            result["selected_candidate_id"],
            result["confidence"],
        )
        return result

    # ------------------------------------------------------------------
    # Phase 1 — Score each candidate
    # ------------------------------------------------------------------

    async def _llm_score_candidate(self, candidate: dict[str, Any]) -> Optional[dict[str, Any]]:
        """Ask the LLM to score one candidate on the five criteria.

        Returns a dict with keys:
            candidate_id, criterion_scores: {feasibility, impact, …}
        or ``None`` on failure.
        """
        cid = candidate.get("candidate_id", "unknown")
        title = candidate.get("title", "Untitled")
        description = candidate.get("description", "")
        strengths = candidate.get("strengths", [])
        weaknesses = candidate.get("weaknesses", [])

        strengths_str = "\n".join(f"- {s}" for s in strengths) if strengths else "None listed"
        weaknesses_str = "\n".join(f"- {w}" for w in weaknesses) if weaknesses else "None listed"

        system_prompt = (
            "You are an expert evaluator scoring solution candidates. "
            "Return ONLY valid JSON with no markdown fences, no commentary."
        )

        user_prompt = (
            f"Evaluate this solution:\n\n"
            f"**Title:** {title}\n"
            f"**Description:** {description}\n\n"
            f"**Strengths:**\n{strengths_str}\n\n"
            f"**Weaknesses:**\n{weaknesses_str}\n\n"
            f"Score this solution from 0.0 to 1.0 on each of the following criteria:\n"
            f"- feasibility\n"
            f"- impact\n"
            f"- innovation\n"
            f"- scalability\n"
            f"- cost_efficiency\n\n"
            f"Output JSON with key \"criterion_scores\": {{\"feasibility\": 0.0, ...}}\n"
            f"Example:\n"
            f'{{"criterion_scores": {{"feasibility": 0.85, "impact": 0.78, '
            f'"innovation": 0.62, "scalability": 0.90, "cost_efficiency": 0.70}}}}'
        )

        try:
            raw = await self.llm.generate(system_prompt=system_prompt, user_prompt=user_prompt)
            logger.debug("LLM score response for {}: {!r:.200}", cid, raw)
        except Exception as exc:
            logger.error("LLM score call failed for {}: {}", cid, exc)
            return None

        parsed = _parse_json(raw) if isinstance(raw, str) else _parse_json(str(raw))
        if parsed is None:
            return None

        criterion_scores = parsed.get("criterion_scores", parsed)
        # Normalise — ensure we have a dict and all 5 keys exist
        if not isinstance(criterion_scores, dict):
            logger.warning("criterion_scores is not a dict for {}", cid)
            return None

        for c in CRITERIA:
            val = criterion_scores.get(c)
            if not isinstance(val, (int, float)):
                criterion_scores[c] = 0.5
            else:
                criterion_scores[c] = max(0.0, min(1.0, float(val)))

        return {
            "candidate_id": cid,
            "criterion_scores": criterion_scores,
            "title": title,
            "confidence": candidate.get("confidence", 0.5),
        }

    # ------------------------------------------------------------------
    # Phase 2 — Select best candidate
    # ------------------------------------------------------------------

    async def _llm_select_best(
        self,
        candidates_with_scores: list[dict[str, Any]],
    ) -> Optional[dict[str, Any]]:
        """Ask the LLM to select the overall best candidate.

        Returns a dict with keys: ``selected_id``, ``reason``, ``confidence``
        or ``None`` on failure.
        """
        lines: list[str] = []
        for c in candidates_with_scores:
            cid = c.get("candidate_id", "?")
            title = c.get("title", "Untitled")
            scores = c.get("criterion_scores", {})
            scores_str = ", ".join(f"{k}={scores.get(k, '?')}" for k in CRITERIA)
            conf = c.get("confidence", "?")
            lines.append(f"- {cid}: {title} | scores: {scores_str} | base_confidence: {conf}")

        candidates_block = "\n".join(lines)

        system_prompt = (
            "You are an expert decision-maker selecting the best solution "
            "from a set of evaluated candidates. Return ONLY valid JSON."
        )

        user_prompt = (
            "Below are the evaluated candidates with their criterion scores:\n\n"
            f"{candidates_block}\n\n"
            "Which solution is best overall? Consider all criteria holistically.\n"
            "Output JSON with these keys:\n"
            '- "selected_id": the candidate_id of the best solution\n'
            '- "reason": a concise explanation (1-3 sentences)\n'
            '- "confidence": a float 0-1 representing your confidence in this selection\n\n'
            "Example:\n"
            '{"selected_id": "C001", "reason": "...", "confidence": 0.92}'
        )

        try:
            raw = await self.llm.generate(system_prompt=system_prompt, user_prompt=user_prompt)
            logger.debug("LLM selection response: {!r:.200}", raw)
        except Exception as exc:
            logger.error("LLM selection call failed: {}", exc)
            return None

        parsed = _parse_json(raw) if isinstance(raw, str) else _parse_json(str(raw))
        if parsed is None:
            return None

        selected_id = parsed.get("selected_id") or parsed.get("selected_candidate_id")
        reason = parsed.get("reason", "")
        confidence = parsed.get("confidence", 0.5)

        if not selected_id:
            logger.warning("LLM selection response missing selected_id: {!r}", parsed)
            return None

        if not isinstance(confidence, (int, float)):
            confidence = 0.5
        confidence = max(0.0, min(1.0, float(confidence)))

        return {
            "selected_candidate_id": str(selected_id),
            "reason": str(reason) if reason else "Selected by LLM evaluation.",
            "confidence": confidence,
        }

    # ------------------------------------------------------------------
    # Fallback — confidence-based selection
    # ------------------------------------------------------------------

    def _fallback_score(self, candidate: dict[str, Any]) -> dict[str, Any]:
        """Generate a default score dict when LLM scoring fails."""
        cid = candidate.get("candidate_id", "unknown")
        base = candidate.get("confidence", 0.5)
        # Distribute evenly with slight variation
        scores = {
            "feasibility": max(0.0, min(1.0, base * 1.0)),
            "impact": max(0.0, min(1.0, base * 0.95)),
            "innovation": max(0.0, min(1.0, base * 0.85)),
            "scalability": max(0.0, min(1.0, base * 0.90)),
            "cost_efficiency": max(0.0, min(1.0, base * 0.80)),
        }
        return {
            "candidate_id": cid,
            "criterion_scores": scores,
            "title": candidate.get("title", "Untitled"),
            "confidence": candidate.get("confidence", 0.5),
        }

    def _fallback_select(self, candidates: list[dict[str, Any]]) -> dict[str, Any]:
        """Fallback: select candidate with the highest confidence score."""
        best = max(candidates, key=lambda c: c.get("confidence", 0.0))
        logger.info(
            "Fallback selection: {} (confidence={})",
            best.get("candidate_id", "unknown"),
            best.get("confidence", 0.0),
        )
        return {
            "selected_candidate_id": best.get("candidate_id", ""),
            "reason": (
                f"Selected based on highest confidence score "
                f"({best.get('confidence', 0.0):.2f}) as fallback."
            ),
            "confidence": best.get("confidence", 0.5),
        }

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _empty_result() -> dict[str, Any]:
        return {
            "selected_candidate_id": "",
            "decision_type": "best_solution",
            "reason": "No candidates provided.",
            "strengths": [],
            "weaknesses": [],
            "confidence": 0.0,
            "alternative_solutions_considered": [],
            "criterion_scores": {},
        }


# ── Module-level helpers ───────────────────────────────────────────────────────


def log_scores(scored: list[dict[str, Any]]) -> None:
    """Log a summary table of criterion scores for all candidates."""
    for entry in scored:
        cid = entry.get("candidate_id", "?")
        scores = entry.get("criterion_scores", {})
        parts = ", ".join(f"{k}={scores.get(k):.2f}" for k in CRITERIA if scores.get(k) is not None)
        logger.info("  Scores | {} | {}", cid, parts)
