"""
Configurable weighted scoring engine for ranking ideas.

Every component score is calculated from actual idea data (confidence,
advantages, evidence, risks, etc.) and combined using configurable weights.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from typing import Any, Optional

from loguru import logger

from app.core.config import settings


@dataclass
class RankingWeights:
    """Configurable weights for the ranking formula.

    Each field corresponds to a component score in the ranking calculation.
    Positive weights reward the component; negative weights penalise it.

    Default values are loaded from :class:`app.core.config.Settings`.
    """

    confidence: float = 1.0
    support_count: float = 0.8
    evidence_quality: float = 0.7
    novelty: float = 0.5
    feasibility: float = 0.6
    scalability: float = 0.4
    risk_penalty: float = -0.9
    cost_penalty: float = -0.7


class RankingService:
    """Configurable weighted scoring engine for ranking ideas.

    Parameters
    ----------
    weights:
        Optional custom weights.  Falls back to ``RankingWeights`` loaded
        from application settings if ``None``.
    """

    def __init__(self, weights: Optional[RankingWeights] = None) -> None:
        self.weights = weights or self._default_weights()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def rank_ideas(
        self,
        ideas: list[dict],
        clusters: Optional[list[dict]] = None,
    ) -> list[dict]:
        """Rank ideas using the weighted formula.

        Parameters
        ----------
        ideas:
            List of idea dicts (as produced by the normalisation node).
            Expected fields include ``idea_id``, ``title``, ``summary``,
            ``category``, ``confidence``, ``advantages``, ``evidence``,
            ``references``, ``risks``, ``required_resources``.
        clusters:
            Optional list of cluster dicts.  If provided the ``cluster_id``
            from the containing cluster is attached to each result.

        Returns
        -------
        list[dict]
            Ranked results sorted descending by ``final_score``, each with:

            - ``idea_id`` – the idea identifier
            - ``final_score`` – weighted sum of all component scores
            - ``component_scores`` – dict of individual component values
            - ``cluster_id`` – optional, from the cluster lookup
            - ``rank`` – 1-based rank position
        """
        if not ideas:
            logger.warning("No ideas provided for ranking")
            return []

        # Build cluster lookup (idea_id → cluster_id) if clusters given
        cluster_lookup: dict[str, str] = {}
        if clusters:
            for cluster in clusters:
                cid = cluster.get("cluster_id", "")
                for idea_id in cluster.get("idea_ids", []):
                    cluster_lookup[idea_id] = cid

        # Calculate scores for every idea
        results: list[dict[str, Any]] = []
        for idea in ideas:
            idea_id = idea.get("idea_id", "")
            component_scores = self._calculate_component_scores(idea)
            final_score = self._weighted_sum(component_scores)

            results.append({
                "idea_id": idea_id,
                "final_score": round(max(0.0, final_score), 4),
                "component_scores": {
                    k: round(v, 4) for k, v in component_scores.items()
                },
                "cluster_id": cluster_lookup.get(idea_id),
            })

        # Sort descending by final_score
        results.sort(key=lambda r: r["final_score"], reverse=True)

        # Assign 1-based rank
        for idx, result in enumerate(results, start=1):
            result["rank"] = idx

        return results

    # ------------------------------------------------------------------
    # Component score calculation
    # ------------------------------------------------------------------

    def _calculate_component_scores(self, idea: dict) -> dict[str, float]:
        """Calculate all component scores from a single idea dict.

        Returns
        -------
        dict with keys ``confidence``, ``support_count``,
        ``evidence_quality``, ``novelty``, ``feasibility``,
        ``scalability``, ``risk_penalty``, ``cost_penalty``.
        """
        return {
            "confidence": self._score_confidence(idea),
            "support_count": self._score_support_count(idea),
            "evidence_quality": self._score_evidence_quality(idea),
            "novelty": self._score_novelty(idea),
            "feasibility": self._score_feasibility(idea),
            "scalability": self._score_scalability(idea),
            "risk_penalty": self._score_risk_penalty(idea),
            "cost_penalty": self._score_cost_penalty(idea),
        }

    # ------------------------------------------------------------------
    # Individual component score implementations
    # ------------------------------------------------------------------

    @staticmethod
    def _score_confidence(idea: dict) -> float:
        """Confidence score directly from ``idea.confidence`` (clamped 0-1)."""
        return max(0.0, min(1.0, idea.get("confidence", 0.5)))

    @staticmethod
    def _score_support_count(idea: dict) -> float:
        """Support count based on number of advantages and evidence items.

        Formula: ``min(1.0, len(advantages) / 5 + len(evidence) / 3)``
        """
        advantages = idea.get("advantages", []) or []
        evidence = idea.get("evidence", []) or []
        score = len(advantages) / 5.0 + len(evidence) / 3.0
        return min(1.0, score)

    @staticmethod
    def _score_evidence_quality(idea: dict) -> float:
        """Evidence quality based on evidence and reference counts.

        Formula: ``min(1.0, len(evidence) * 0.2 + len(references) * 0.15)``
        """
        evidence = idea.get("evidence", []) or []
        references = idea.get("references", []) or []
        score = len(evidence) * 0.2 + len(references) * 0.15
        return min(1.0, score)

    @staticmethod
    def _score_novelty(idea: dict) -> float:
        """Novelty heuristic based on keywords in category, title, and summary.

        Starts at 0.5 and is adjusted upward by high-novelty keywords
        (``"gnn"``, ``"emotion"``, ``"transformer"``, …) and downward by
        low-novelty keywords (``"rule-based"``, ``"traditional"``, …).
        """
        category = (idea.get("category", "") or "").lower()
        title = (idea.get("title", "") or "").lower()
        summary = (idea.get("summary", "") or "").lower()
        combined = f"{category} {title} {summary}"

        high_novelty = {
            "innovation", "novel", "state-of-the-art", "cutting-edge",
            "multimodal", "gnn", "graph neural", "deep learning",
            "transformer", "emotion", "social graph", "contrastive",
            "interactive", "chatbot", "reinforcement", "generative",
            "few-shot", "zero-shot", "self-supervised",
        }
        low_novelty = {
            "rule-based", "traditional", "conventional", "standard",
            "incremental", "maintenance", "legacy", "basic",
        }

        high_count = sum(1 for kw in high_novelty if kw in combined)
        low_count = sum(1 for kw in low_novelty if kw in combined)

        novelty = 0.5 + (high_count * 0.12) - (low_count * 0.1)
        return max(0.0, min(1.0, novelty))

    @staticmethod
    def _score_feasibility(idea: dict) -> float:
        """Feasibility based on inverse of ``required_resources`` count.

        Fewer required resources → higher feasibility.
        """
        resources = idea.get("required_resources", []) or []
        if not resources:
            return 1.0
        score = 1.0 / (1.0 + len(resources) * 0.35)
        return max(0.0, score)

    @staticmethod
    def _score_scalability(idea: dict) -> float:
        """Scalability heuristic based on keywords in title, summary, category.

        Starts at 0.4 and is adjusted upward by scalability-positive keywords
        (``"microservice"``, ``"distributed"``, ``"kubernetes"``, …) and
        downward by scalability-negative keywords (``"monolithic"``, …).
        """
        text = (
            f"{idea.get('title', '')} {idea.get('summary', '')} "
            f"{idea.get('category', '')}"
        ).lower()

        pos_keywords = {
            "scalab", "microservice", "distributed", "cloud", "kubernetes",
            "horizontal", "vertical", "auto-scaling", "load balanc",
            "infrastructure", "pipeline", "real-time", "high throughput",
            "million", "concurrent", "parallel", "elastic", "container",
        }
        neg_keywords = {
            "monolithic", "single-node", "single server", "small-scale",
        }

        pos_count = sum(1 for kw in pos_keywords if kw in text)
        neg_count = sum(1 for kw in neg_keywords if kw in text)

        score = 0.4 + (pos_count * 0.15) - (neg_count * 0.15)
        return max(0.0, min(1.0, score))

    @staticmethod
    def _score_risk_penalty(idea: dict) -> float:
        """Risk penalty: average of ``severity * likelihood`` for each risk.

        Returns a **negative** value (penalty) capped at -1.0.
        """
        risks = idea.get("risks", []) or []
        if not risks:
            return 0.0

        penalties: list[float] = []
        for risk in risks:
            severity = float(risk.get("severity", 0.5))
            likelihood = float(risk.get("likelihood", 0.5))
            penalties.append(severity * likelihood)

        avg_penalty = sum(penalties) / len(penalties) if penalties else 0.0
        return -min(1.0, avg_penalty)

    @staticmethod
    def _score_cost_penalty(idea: dict) -> float:
        """Cost penalty based on ``required_resources`` count and content.

        Each resource adds a base cost.  Resources mentioning expensive
        infrastructure (``"gpu"``, ``"server"``, ``"cluster"``, …) add extra.

        Returns a **negative** value (penalty) capped at -1.0.
        """
        resources = idea.get("required_resources", []) or []
        if not resources:
            return 0.0

        base_penalty = len(resources) * 0.12
        text = " ".join(str(r) for r in resources).lower()

        expensive = {"gpu", "server", "cluster", "enterprise", "dedicated", "license"}
        expensive_count = sum(1 for kw in expensive if kw in text)

        total = base_penalty + (expensive_count * 0.1)
        return -min(1.0, total)

    # ------------------------------------------------------------------
    # Weighted sum
    # ------------------------------------------------------------------

    def _weighted_sum(self, component_scores: dict[str, float]) -> float:
        """Combine component scores using configured weights."""
        w = self.weights
        return (
            component_scores.get("confidence", 0.0) * w.confidence
            + component_scores.get("support_count", 0.0) * w.support_count
            + component_scores.get("evidence_quality", 0.0) * w.evidence_quality
            + component_scores.get("novelty", 0.0) * w.novelty
            + component_scores.get("feasibility", 0.0) * w.feasibility
            + component_scores.get("scalability", 0.0) * w.scalability
            + component_scores.get("risk_penalty", 0.0) * w.risk_penalty
            + component_scores.get("cost_penalty", 0.0) * w.cost_penalty
        )

    # ------------------------------------------------------------------
    # Default weights factory
    # ------------------------------------------------------------------

    @staticmethod
    def _default_weights() -> RankingWeights:
        """Load weights from :class:`app.core.config.Settings`."""
        return RankingWeights(
            confidence=settings.RANKING_WEIGHT_CONFIDENCE,
            support_count=settings.RANKING_WEIGHT_SUPPORT,
            evidence_quality=settings.RANKING_WEIGHT_EVIDENCE,
            novelty=settings.RANKING_WEIGHT_NOVELTY,
            feasibility=settings.RANKING_WEIGHT_FEASIBILITY,
            scalability=settings.RANKING_WEIGHT_SCALABILITY,
            risk_penalty=settings.RANKING_WEIGHT_RISK_PENALTY,
            cost_penalty=settings.RANKING_WEIGHT_COST_PENALTY,
        )
