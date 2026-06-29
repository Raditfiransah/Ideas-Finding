"""
Idea Normalizer — standardises raw agent ideas into a uniform format.

Raw ideas produced by LLM agents often contain missing fields, inconsistent
types, and extraneous whitespace.  This service ensures every idea adheres
to a guaranteed schema so downstream stages (deduplication, clustering,
ranking) can operate safely.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from loguru import logger

# ── Fields that are guaranteed to exist as lists in the output ──────────────
_LIST_FIELDS = frozenset({
    "advantages",
    "disadvantages",
    "risks",
    "assumptions",
    "required_resources",
    "evidence",
    "references",
})

# ── Fields that are stripped and kept as strings ────────────────────────────
_STRING_FIELDS = frozenset({"title", "summary"})


class IdeaNormalizer:
    """Normalize raw agent ideas into a consistent, complete format.

    Usage::

        normalizer = IdeaNormalizer()
        raw = [{"title": "  My Idea  ", "confidence": 1.5}, ...]
        normalized = await normalizer.normalize(raw)
    """

    async def normalize(self, raw_ideas: list[dict]) -> list[dict]:
        """Normalise a batch of raw agent ideas.

        Each idea is processed independently.  If a single idea fails to
        normalise (e.g. due to an unexpected type) a safe fallback entry is
        returned in its place so the pipeline can continue.

        Parameters
        ----------
        raw_ideas:
            List of raw idea dictionaries with potentially incomplete or
            inconsistent fields (e.g. missing ``agent_type``, ``confidence``
            outside [0, 1], list fields that are ``None`` instead of ``[]``).

        Returns
        -------
        List of normalised dictionaries with a guaranteed shape.
        """
        if not raw_ideas:
            logger.warning("normalize called with empty list — returning []")
            return []

        normalized: list[dict[str, Any]] = []
        failures = 0

        for idx, raw in enumerate(raw_ideas):
            if not isinstance(raw, dict):
                logger.warning("Idea at index {} is not a dict, using fallback", idx)
                normalized.append(self._fallback(raw))
                failures += 1
                continue

            try:
                item = self._normalize_single(raw)
                normalized.append(item)
            except Exception as exc:
                logger.opt(exception=True).error(
                    "Failed to normalize idea at index {}: {}", idx, exc
                )
                normalized.append(self._fallback(raw))
                failures += 1

        if failures:
            logger.warning(
                "Normalized {} ideas ({} failures out of {})",
                len(normalized),
                failures,
                len(raw_ideas),
            )
        else:
            logger.info("Successfully normalized {} ideas", len(normalized))

        return normalized

    # ------------------------------------------------------------------
    # Internal: single-idea normalisation
    # ------------------------------------------------------------------

    def _normalize_single(self, raw: dict) -> dict[str, Any]:
        """Normalise a single raw idea dictionary."""
        item: dict[str, Any] = {}

        # ── String fields (strip whitespace) ──────────────────────────────
        for field in _STRING_FIELDS:
            value = raw.get(field)
            item[field] = str(value).strip() if value is not None else ""

        # ── agent_type ────────────────────────────────────────────────────
        agent_type = raw.get("agent_type")
        if agent_type is not None and isinstance(agent_type, str):
            item["agent_type"] = agent_type.strip() or "unknown"
        else:
            item["agent_type"] = "unknown"

        # ── category ──────────────────────────────────────────────────────
        category = raw.get("category")
        if category is not None and isinstance(category, str):
            item["category"] = category.strip() or "Uncategorized"
        else:
            item["category"] = "Uncategorized"

        # ── confidence (clamp to [0.0, 1.0]) ──────────────────────────────
        confidence = raw.get("confidence", 0.0)
        if not isinstance(confidence, (int, float)):
            confidence = 0.0
        item["confidence"] = max(0.0, min(1.0, float(confidence)))

        # ── List fields (default to empty list) ───────────────────────────
        for field in _LIST_FIELDS:
            val = raw.get(field)
            if isinstance(val, list):
                item[field] = val
            elif val is None:
                item[field] = []
            else:
                # Non-list value — wrap in a list so downstream code does
                # not break, but log a warning so the issue is visible.
                logger.debug("Wrapping non-list field {!r} into a list", field)
                item[field] = [val] if val else []

        # ── Identifier ────────────────────────────────────────────────────
        # If the raw idea already carries an ``idea_id``, reuse it as the
        # stable ``normalized_id``.  Otherwise generate a new UUID.
        idea_id = raw.get("idea_id")
        if isinstance(idea_id, str) and idea_id.strip():
            item["normalized_id"] = idea_id.strip()
        else:
            item["normalized_id"] = str(uuid.uuid4())

        # Preserve the original ``idea_id`` if it was provided (allows
        # callers to trace back to the source agent's identifier).
        if "idea_id" in raw:
            item["idea_id"] = raw["idea_id"]

        # ── Timestamp ─────────────────────────────────────────────────────
        item["normalized_at"] = datetime.utcnow().isoformat()

        # ── Pass-through: copy any extra fields the raw idea may contain,
        #    e.g. ``reasoning``, ``context``, etc.  This preserves data
        #    that downstream stages (clustering, fusion) might need.
        known: set[str] = (
            _STRING_FIELDS
            | _LIST_FIELDS
            | {"agent_type", "category", "confidence", "idea_id",
               "normalized_id", "normalized_at"}
        )
        for key, value in raw.items():
            if key not in known:
                item[key] = value

        return item

    # ------------------------------------------------------------------
    # Safe fallback
    # ------------------------------------------------------------------

    @staticmethod
    def _fallback(raw: Any) -> dict[str, Any]:
        """Return a minimal safe entry when normalisation of *raw* fails."""
        idea_id = ""
        if isinstance(raw, dict):
            idea_id = str(raw.get("idea_id", ""))
        return {
            "title": "",
            "summary": "",
            "agent_type": "unknown",
            "category": "Uncategorized",
            "confidence": 0.0,
            "normalized_id": idea_id.strip() if idea_id.strip() else str(uuid.uuid4()),
            "normalized_at": datetime.utcnow().isoformat(),
            "advantages": [],
            "disadvantages": [],
            "risks": [],
            "assumptions": [],
            "required_resources": [],
            "evidence": [],
            "references": [],
        }
