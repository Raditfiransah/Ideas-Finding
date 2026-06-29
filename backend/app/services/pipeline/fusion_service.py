"""
LLM-based idea fusion service.

Takes top-ranked ideas, groups them by cluster affinity, and uses an LLM to
generate hybrid fused solutions. Falls back to a deterministic structural merge
when the LLM call fails.
"""

from __future__ import annotations

import json
import re
from typing import Any, Optional

from loguru import logger

from app.services.llm import LLMFactory


class FusionService:
    """Combine top-ranked ideas into novel hybrid solutions via LLM."""

    def __init__(self, provider: str = "openai") -> None:
        self._llm = LLMFactory.create(provider)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def fuse_ideas(
        self,
        ranked_ideas: list[dict[str, Any]],
        clusters: Optional[list[dict[str, Any]]] = None,
    ) -> list[dict[str, Any]]:
        """Generate fused solutions from the top-ranked ideas.

        **Strategy**

        1. Take the top 9 ideas (or all if fewer are available).
        2. Group them into 3 groups of 3 based on **cluster affinity**
           (ideas from the same cluster are fused together).  If clusters
           are not available, fall back to simple rank-order grouping:
           ``[0,1,2]``, ``[3,4,5]``, ``[6,7,8]``.
        3. For each group invoke the LLM to produce a fused solution.
        4. If the LLM fails, use the deterministic ``_manual_fusion``
           fallback.

        Parameters
        ----------
        ranked_ideas:
            Ideas sorted by rank (highest score first).  Each dict is
            expected to contain at least ``idea_id``, ``title``,
            ``summary``, and ``confidence``.
        clusters:
            Optional cluster assignments.  Each dict should contain
            ``cluster_id`` and ``idea_ids``.

        Returns
        -------
        list[dict]
            A list of fusion dicts with the schema described in the
            class docstring.
        """
        # Step 1 – take the top 9
        top = ranked_ideas[:9]
        if not top:
            logger.warning("No ideas provided to FusionService; returning empty list.")
            return []

        # Step 2 – group ideas
        groups = self._group_ideas(top, clusters or [])
        logger.info(
            "Fusion groups formed: {} groups from {} top ideas",
            len(groups),
            len(top),
        )

        # Step 3 & 4 – fuse each group
        fusions: list[dict[str, Any]] = []
        for idx, group in enumerate(groups):
            fusion = await self._llm_fuse(group)
            if fusion is None:
                logger.warning(
                    "LLM fusion failed for group {}; using manual fallback", idx
                )
                fusion = self._manual_fusion(group)
            # Assign a stable identifier
            fusion["fusion_id"] = f"fusion_{idx + 1:03d}"
            # Ensure source_idea_ids is present
            if "source_idea_ids" not in fusion:
                fusion["source_idea_ids"] = [g["idea_id"] for g in group]
            fusions.append(fusion)

        return fusions

    # ------------------------------------------------------------------
    # Grouping logic
    # ------------------------------------------------------------------

    def _group_ideas(
        self,
        ideas: list[dict[str, Any]],
        clusters: list[dict[str, Any]],
    ) -> list[list[dict[str, Any]]]:
        """Split *ideas* into groups of **3** (except possibly the last).

        **Cluster-affinity grouping**

        * Build a reverse mapping ``idea_id → cluster_id``.
        * Walk through the ranked list and collect up to 3 ideas that
          share the same cluster.  If fewer than 3 exist in that cluster,
          pad with the next-best unassigned ideas.
        * If *clusters* is empty, group purely by rank:
          ``[0,1,2]``, ``[3,4,5]``, ``[6,7,8]``.
        """
        if not clusters:
            return self._group_by_rank(ideas)

        # Build lookup: idea_id → cluster_id
        idea_to_cluster: dict[str, str] = {}
        for cl in clusters:
            for iid in cl.get("idea_ids", []):
                idea_to_cluster[str(iid)] = cl["cluster_id"]

        assigned: set[str] = set()
        groups: list[list[dict[str, Any]]] = []

        # Cluster-first pass
        for cl in clusters:
            cid = cl["cluster_id"]
            # Collect unassigned ideas that belong to this cluster
            cluster_ideas = [
                idea
                for idea in ideas
                if idea.get("idea_id") in idea_to_cluster
                and idea_to_cluster[idea["idea_id"]] == cid
                and idea["idea_id"] not in assigned
            ]
            if not cluster_ideas:
                continue

            # Take up to 3 from this cluster
            group = cluster_ideas[:3]
            for g in group:
                assigned.add(g["idea_id"])

            # Pad with unassigned if fewer than 3
            if len(group) < 3:
                for idea in ideas:
                    if idea["idea_id"] not in assigned:
                        group.append(idea)
                        assigned.add(idea["idea_id"])
                        if len(group) == 3:
                            break

            groups.append(group)

        # Collect any remaining unassigned ideas
        remaining = [idea for idea in ideas if idea["idea_id"] not in assigned]
        for i in range(0, len(remaining), 3):
            chunk = remaining[i : i + 3]
            groups.append(chunk)
            for idea in chunk:
                assigned.add(idea["idea_id"])

        return groups

    def _group_by_rank(
        self,
        ideas: list[dict[str, Any]],
    ) -> list[list[dict[str, Any]]]:
        """Fallback: group by rank order in chunks of 3."""
        return [ideas[i : i + 3] for i in range(0, len(ideas), 3)]

    # ------------------------------------------------------------------
    # LLM fusion
    # ------------------------------------------------------------------

    async def _llm_fuse(
        self,
        ideas_group: list[dict[str, Any]],
    ) -> Optional[dict[str, Any]]:
        """Ask the LLM to fuse *ideas_group* into a single combined solution.

        Returns ``None`` if the call or parsing fails so the caller can
        fall back to ``_manual_fusion``.
        """
        if not ideas_group:
            return None

        # Build a concise description of each idea for the prompt
        ideas_desc = []
        for idea in ideas_group:
            title = idea.get("title", "Untitled")
            summary = idea.get("summary", "")
            # Truncate summary to keep prompt manageable
            if len(summary) > 300:
                summary = summary[:300] + "…"
            ideas_desc.append(f"- **{title}**: {summary}")

        n = len(ideas_group)
        ideas_text = "\n".join(ideas_desc)

        system_prompt = (
            "You are an expert at synthesizing and combining ideas. "
            "Your task is to merge the given ideas into a single powerful "
            "hybrid solution. Always output **valid JSON only** — no "
            "markdown fences, no extra commentary."
        )

        user_prompt = (
            f"Combine these {n} ideas into a single powerful solution.\n\n"
            f"{ideas_text}\n\n"
            "Output a JSON object with exactly these keys:\n"
            "  - \"title\": a concise name for the fused solution\n"
            "  - \"description\": a detailed description (2-4 sentences)\n"
            "  - \"how_combined\": explain how the source ideas were merged\n"
            "  - \"strengths\": array of exactly 3 strengths\n"
            "  - \"weaknesses\": array of exactly 3 weaknesses\n"
            "  - \"confidence\": a number between 0.0 and 1.0\n\n"
            "Return ONLY the JSON object, nothing else."
        )

        try:
            raw = await self._llm.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.7,
                max_tokens=2048,
            )
        except Exception as exc:
            logger.warning("LLM generate() raised an error: {}", exc)
            return None

        # The response may be a string or a BaseModel instance
        if not isinstance(raw, str):
            # If the provider already parsed the response_model, convert
            try:
                return raw.model_dump() if hasattr(raw, "model_dump") else dict(raw)
            except Exception:
                return None

        return self._parse_llm_json(raw)

    # ------------------------------------------------------------------
    # JSON parsing helpers
    # ------------------------------------------------------------------

    _JSON_BLOCK_RE = re.compile(
        r"```(?:json)?\s*\n?(.*?)\n?```", re.DOTALL | re.IGNORECASE
    )

    def _parse_llm_json(self, text: str) -> Optional[dict[str, Any]]:
        """Robustly extract a JSON object from *text*.

        Handles:
        * Plain JSON (no fences).
        * JSON wrapped in ```json … ``` or ``` … ``` blocks.
        * Leading/trailing whitespace or conversational fluff.
        """
        # Try extracting from a markdown code block first
        match = self._JSON_BLOCK_RE.search(text)
        candidate = match.group(1).strip() if match else text.strip()

        # Fallback: find the first { and last }
        if not candidate.startswith("{"):
            brace_start = candidate.find("{")
            brace_end = candidate.rfind("}")
            if brace_start != -1 and brace_end != -1:
                candidate = candidate[brace_start : brace_end + 1]

        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError as exc:
            logger.warning("Failed to parse LLM JSON response: {}", exc)
            logger.debug("Raw response was:\n{}", text)
            return None

        if not isinstance(parsed, dict):
            logger.warning("LLM response was not a JSON object: {}", type(parsed))
            return None

        # Ensure required keys exist with defaults
        parsed.setdefault("title", "Fused Solution")
        parsed.setdefault("description", "")
        parsed.setdefault("how_combined", "")
        parsed.setdefault("strengths", [])
        parsed.setdefault("weaknesses", [])
        confidence = parsed.get("confidence")
        if confidence is None or not isinstance(confidence, (int, float)):
            parsed["confidence"] = self._weighted_confidence(parsed)
        else:
            parsed["confidence"] = max(0.0, min(1.0, float(confidence)))

        return parsed

    # ------------------------------------------------------------------
    # Manual fallback
    # ------------------------------------------------------------------

    def _manual_fusion(self, ideas_group: list[dict[str, Any]]) -> dict[str, Any]:
        """Deterministic fallback: create a fusion by combining titles and
        summaries."""
        titles = [g.get("title", "Untitled") for g in ideas_group]
        summaries = [g.get("summary", "") for g in ideas_group]

        return {
            "title": " + ".join(titles),
            "description": " | ".join(
                s for s in summaries if s
            ) or "Combined solution from multiple ideas.",
            "how_combined": (
                "Individual ideas were merged structurally: their titles "
                "were concatenated and descriptions combined."
            ),
            "strengths": self._collect_unique(ideas_group, "advantages") or [
                "Synthesizes multiple perspectives"
            ],
            "weaknesses": self._collect_unique(ideas_group, "disadvantages") or [
                "May lack deep integration between components"
            ],
            "confidence": self._weighted_confidence(ideas_group),
        }

    @staticmethod
    def _collect_unique(
        ideas_group: list[dict[str, Any]],
        field: str,
        max_items: int = 3,
    ) -> list[str]:
        """Gather up to *max_items* unique values of *field* from the group."""
        seen: set[str] = set()
        result: list[str] = []
        for idea in ideas_group:
            for item in idea.get(field, []):
                if item not in seen:
                    seen.add(item)
                    result.append(item)
                    if len(result) >= max_items:
                        return result
        return result

    def _weighted_confidence(self, ideas_group: list[dict[str, Any]]) -> float:
        """Compute a confidence score as a weighted average of the source
        ideas' confidence scores."""
        scores = [
            max(0.0, min(1.0, float(g.get("confidence", 0.5))))
            for g in ideas_group
        ]
        if not scores:
            return 0.5
        return round(sum(scores) / len(scores), 2)
