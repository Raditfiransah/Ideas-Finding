"""
Consensus Builder service.

Converts LLM-generated fusions into structured candidate solutions with
tradeoff analysis derived from the fusion content.  This is a purely
structural service — no LLM calls are made.
"""

from __future__ import annotations

import re
from typing import Any, Optional

from loguru import logger


class ConsensusBuilder:
    """Build candidate solutions from fusion results."""

    # Regex to detect terms that commonly appear in tradeoff pairs.
    _TRADEOFF_KEYWORDS: list[tuple[str, str]] = [
        (r"\baccuracy\b", r"\bcost\b"),
        (r"\bprivacy\b", r"\bpersonalization\b"),
        (r"\bperformance\b", r"\bresource\b"),
        (r"\bprecision\b", r"\brecall\b"),
        (r"\blatency\b", r"\bthroughput\b"),
        (r"\bcomplexity\b", r"\bmaint(?:ainability|enance)\b"),
        (r"\bspeed\b", r"\bquality\b"),
        (r"\bscalab(?:ility|le)\b", r"\bcost\b"),
        (r"\bgenerali(?:z|s)ation\b", r"\bfit\b"),
        (r"\bflexibility\b", r"\bstability\b"),
        (r"\bexplor(?:ation|e)\b", r"\bexploit(?:ation|e)\b"),
        (r"\bbias\b", r"\bfairness\b"),
        (r"\bsecurity\b", r"\busability\b"),
        (r"\bcustomiz(?:ation|e)\b", r"\bsimplicit(?:y|ication)\b"),
        (r"\breal.time\b", r"\bbatch\b"),
        (r"\bnovelty\b", r"\bfamiliarity\b"),
        (r"\bdiversity\b", r"\brelevance\b"),
    ]

    def __init__(self) -> None:
        self._counter: int = 0

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def build_candidates(
        self,
        fusions: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Convert each fusion dict into a structured candidate solution.

        Parameters
        ----------
        fusions:
            List of fusion dicts as produced by :class:`FusionService`.
            Each dict is expected to contain at least ``title``,
            ``description``, ``strengths``, ``weaknesses``,
            ``confidence``, and optionally ``source_idea_ids`` and
            ``how_combined``.

        Returns
        -------
        list[dict[str, Any]]
            Candidate dicts with the following schema:

            .. code-block:: python

                {
                    "candidate_id": "C001",
                    "title": str,
                    "description": str,
                    "strengths": list[str],
                    "weaknesses": list[str],
                    "tradeoffs": list[str],      # e.g. "Accuracy vs Cost"
                    "confidence": float,
                    "supporting_evidence_count": int,
                    "review_notes": list[str],
                    "fusion_id": str,            # reference to source fusion
                }
        """
        if not fusions:
            logger.info("No fusions provided; returning empty candidate list.")
            return []

        candidates: list[dict[str, Any]] = []
        for fusion in fusions:
            self._counter += 1
            candidate = await self._fusion_to_candidate(fusion)
            candidates.append(candidate)

        logger.info(
            "Built {} candidate(s) from {} fusion(s)",
            len(candidates),
            len(fusions),
        )
        return candidates

    # ------------------------------------------------------------------
    # Conversion logic
    # ------------------------------------------------------------------

    async def _fusion_to_candidate(
        self,
        fusion: dict[str, Any],
    ) -> dict[str, Any]:
        """Transform a single fusion dict into a candidate."""
        strengths: list[str] = fusion.get("strengths", [])
        weaknesses: list[str] = fusion.get("weaknesses", [])

        return {
            "candidate_id": f"C{self._counter:03d}",
            "title": fusion.get("title", "Untitled Candidate"),
            "description": fusion.get("description", ""),
            "strengths": strengths,
            "weaknesses": weaknesses,
            "tradeoffs": self._identify_tradeoffs(strengths, weaknesses),
            "confidence": max(0.0, min(1.0, float(fusion.get("confidence", 0.5)))),
            "supporting_evidence_count": self._count_supporting_evidence(fusion),
            "review_notes": self._build_review_notes(fusion),
            "fusion_id": fusion.get("fusion_id", ""),
        }

    # ------------------------------------------------------------------
    # Tradeoff identification
    # ------------------------------------------------------------------

    def _identify_tradeoffs(
        self,
        strengths: list[str],
        weaknesses: list[str],
    ) -> list[str]:
        """Analyze strengths and weaknesses to identify key tradeoffs.

        The method normalises all text to lowercase and searches for
        known keyword pairs (e.g. "accuracy" + "cost" →
        ``"Accuracy vs Cost"``).  It also attempts a simple heuristic:
        if a strength and a weakness reference opposing concepts those
        are paired as well.

        Returns
        -------
        list[str]
            Tradeoff strings like ``"Accuracy vs Cost"``.
        """
        tradeoffs: list[str] = []
        seen: set[str] = set()

        all_text_lower = " ".join(
            [s.lower() for s in strengths] + [w.lower() for w in weaknesses]
        )

        # -- Known keyword pairs ---------------------------------------
        for a_pattern, b_pattern in self._TRADEOFF_KEYWORDS:
            a_match = re.search(a_pattern, all_text_lower)
            b_match = re.search(b_pattern, all_text_lower)
            if a_match and b_match:
                label = f"{a_match.group(0).capitalize()} vs {b_match.group(0).capitalize()}"
                if label not in seen:
                    tradeoffs.append(label)
                    seen.add(label)

        # -- Heuristic: opposing concepts in strength vs weakness -------
        for s in strengths:
            for w in weaknesses:
                pair = self._find_opposing_pair(s, w)
                if pair and pair not in seen:
                    tradeoffs.append(pair)
                    seen.add(pair)

        # -- Ensure we always return at least something -----------------
        if not tradeoffs:
            tradeoffs.append("Complexity vs Simplicity")

        return tradeoffs[:5]  # cap at 5 tradeoffs

    @staticmethod
    def _find_opposing_pair(
        strength: str,
        weakness: str,
    ) -> Optional[str]:
        """Try to extract an opposing concept pair from one strength and
        one weakness string.

        This is a lightweight heuristic: if the two strings share a
        common domain but contain contrasting directional words, we
        produce a pair.
        """
        s_lower = strength.lower()
        w_lower = weakness.lower()

        # Directional / antonym indicators
        opposites: list[tuple[str, str, str]] = [
            # (domain_word, polarity_a, polarity_b)
            ("cost", "low", "high"),
            ("cost", "cheap", "expensive"),
            ("complex", "simple", "complex"),
            ("complexity", "low", "high"),
            ("speed", "fast", "slow"),
            ("performance", "high", "low"),
            ("accuracy", "high", "low"),
            ("scalability", "scalable", "limited"),
            ("flexibility", "flexible", "rigid"),
            ("privacy", "strong", "weak"),
            ("security", "secure", "vulnerable"),
            ("efficiency", "efficient", "inefficient"),
        ]

        for domain, pol_a, pol_b in opposites:
            if domain in s_lower or domain in w_lower:
                if pol_a in s_lower and pol_b in w_lower:
                    return f"{pol_a.capitalize()} {domain.capitalize()} vs {pol_b.capitalize()} {domain.capitalize()}"
                if pol_b in s_lower and pol_a in w_lower:
                    return f"{pol_b.capitalize()} {domain.capitalize()} vs {pol_a.capitalize()} {domain.capitalize()}"

        return None

    # ------------------------------------------------------------------
    # Evidence count
    # ------------------------------------------------------------------

    @staticmethod
    def _count_supporting_evidence(fusion: dict[str, Any]) -> int:
        """Estimate the number of supporting evidence items referenced in
        the fusion.

        The estimate is derived from:
        * Explicit ``source_idea_ids`` length.
        * Number of ``strengths`` and ``weaknesses`` (each counts as a
          point of supporting reasoning).
        * The ``description`` and ``how_combined`` fields are scanned
          for evidence-like phrases (e.g. references to papers, studies,
          data sources).
        """
        count = 0

        # Source ideas each carry their own evidence
        source_ids = fusion.get("source_idea_ids", [])
        if isinstance(source_ids, list):
            count += len(source_ids)

        # Each strength/weakness is a reasoned point
        count += len(fusion.get("strengths", []))
        count += len(fusion.get("weaknesses", []))

        # Scan text fields for evidence-like references
        for field in ("description", "how_combined"):
            text = fusion.get(field, "")
            if not isinstance(text, str):
                continue
            # Count mentions of known evidence indicators
            indicators = [
                r"\bpaper\b",
                r"\bresearch\b",
                r"\bstudy\b",
                r"\bsurvey\b",
                r"\bexperiment\b",
                r"\bevaluation\b",
                r"\bbenchmark\b",
                r"\bdata\s+source\b",
                r"\baccording\s+to\b",
                r"\breference\b",
                r"\bcitation\b",
                r"\b(found|shown|demonstrated)\s+(that|by)\b",
            ]
            for pattern in indicators:
                count += len(re.findall(pattern, text, re.IGNORECASE))

        return count

    # ------------------------------------------------------------------
    # Review notes
    # ------------------------------------------------------------------

    @staticmethod
    def _build_review_notes(fusion: dict[str, Any]) -> list[str]:
        """Construct human-readable review notes from the fusion metadata.

        These notes capture *how* the fusion was achieved and any
        confidence caveats that downstream stages (e.g. Judge) should be
        aware of.
        """
        notes: list[str] = []

        how = fusion.get("how_combined", "")
        if how:
            notes.append(f"Merging strategy: {how[:200]}")

        confidence = fusion.get("confidence", 0.5)
        if confidence < 0.5:
            notes.append(
                "Low confidence — consider additional validation before acceptance."
            )
        elif confidence >= 0.9:
            notes.append("High confidence fusion — all source ideas strongly align.")

        source_count = len(fusion.get("source_idea_ids", []))
        if source_count > 0:
            notes.append(f"Synthesised from {source_count} source idea(s).")

        return notes
