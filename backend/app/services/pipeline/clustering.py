"""
LLM-based thematic grouping service for ideas.

Uses an LLM to cluster ideas into thematic groups. If the LLM call fails,
falls back to keyword-based clustering using shared-term grouping.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from typing import Any, Optional

from loguru import logger

from app.core.config import settings
from app.services.llm import LLMFactory


class ClusteringService:
    """LLM-based thematic grouping service for ideas.

    Parameters
    ----------
    provider:
        Optional LLM provider name (e.g. ``"openai"``, ``"anthropic"``).
        Defaults to ``settings.LLM_DEFAULT_PROVIDER``.
    """

    def __init__(self, provider: Optional[str] = None) -> None:
        self._provider_name = provider or settings.LLM_DEFAULT_PROVIDER
        self.llm = LLMFactory.create(self._provider_name)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def cluster_ideas(self, ideas: list[dict]) -> list[dict]:
        """Group ideas into thematic clusters using LLM.

        Falls back to keyword-based clustering if the LLM call fails.

        Parameters
        ----------
        ideas:
            List of idea dicts as produced by the normalization node.
            Expected fields: ``idea_id``, ``title``, ``summary``,
            ``category``, ``agent_type``, ``confidence``, ``advantages``,
            ``evidence``.

        Returns
        -------
        list[dict]
            Clusters with keys: ``cluster_id``, ``name``, ``description``,
            ``idea_ids``, ``average_confidence``, ``total_support``,
            ``coherence_score``.
        """
        if not ideas:
            logger.warning("No ideas provided for clustering")
            return []

        # Try LLM-based clustering first
        try:
            clusters = await self._llm_cluster(ideas)
            if clusters:
                logger.info(
                    "LLM clustering succeeded: {} clusters from {} ideas",
                    len(clusters),
                    len(ideas),
                )
                return clusters
        except Exception as exc:
            logger.warning("LLM clustering failed, falling back: {}", exc)

        # Fallback: keyword-based clustering
        logger.info("Using keyword-based clustering fallback")
        return self._keyword_cluster(ideas)

    # ------------------------------------------------------------------
    # LLM Clustering
    # ------------------------------------------------------------------

    async def _llm_cluster(self, ideas: list[dict]) -> list[dict]:
        """Use LLM to analyse ideas and suggest cluster groupings.

        Builds a prompt summarising every idea and asks the LLM to return a
        JSON array of clusters.  Every idea must be assigned to exactly one
        cluster.

        Returns
        -------
        list[dict]
            Clusters with ``cluster_id``, ``name``, ``description``,
            ``idea_ids``.  Enriched with computed metrics afterwards.
        """
        idea_summaries: list[str] = []
        for idea in ideas:
            idea_summaries.append(
                f"- ID: {idea.get('idea_id', '?')}\n"
                f"  Title: {idea.get('title', 'Untitled')}\n"
                f"  Summary: {idea.get('summary', '')}\n"
                f"  Category: {idea.get('category', 'Uncategorized')}\n"
                f"  Agent: {idea.get('agent_type', 'unknown')}"
            )

        ideas_text = "\n".join(idea_summaries)
        n_ideas = len(ideas)

        system_prompt = (
            "You are an expert at thematic analysis and clustering. "
            "Your task is to group ideas into thematic clusters based on their "
            "content, approach, and underlying concepts."
        )

        user_prompt = (
            f"Given these {n_ideas} ideas, group them into 3-6 thematic clusters.\n\n"
            f"IDEAS:\n{ideas_text}\n\n"
            "Return a JSON array of clusters with this exact schema:\n"
            "[\n"
            '  {\n'
            '    "cluster_id": "C001",\n'
            '    "name": "Short cluster name",\n'
            '    "description": "Brief description of the theme",\n'
            '    "idea_ids": ["idea_id_1", "idea_id_2", ...]\n'
            "  },\n"
            "  ...\n"
            "]\n\n"
            "Rules:\n"
            "1. Every idea must belong to exactly one cluster.\n"
            "2. Cluster names should be descriptive of the common theme.\n"
            "3. Aim for 3-6 clusters depending on the diversity of ideas.\n"
            "4. Return ONLY valid JSON. No markdown, no explanations."
        )

        response = await self.llm.generate(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
        )

        raw: str = response if isinstance(response, str) else str(response)
        clusters_data = self._parse_json_response(raw)

        if not isinstance(clusters_data, list):
            raise ValueError("LLM did not return a JSON array")

        return self._validate_and_enrich(clusters_data, ideas)

    # ------------------------------------------------------------------
    # Keyword-based Clustering (fallback)
    # ------------------------------------------------------------------

    def _keyword_cluster(self, ideas: list[dict]) -> list[dict]:
        """Fallback clustering using keyword extraction and shared-term grouping.

        Extracts meaningful words from each idea's title, summary and category,
        then greedily groups ideas that share common keywords.
        """
        # -- Extract keywords per idea -----------------------------------
        idea_keywords: dict[str, set[str]] = {}
        stopwords = {
            "the", "and", "for", "are", "but", "not", "you", "all", "can",
            "had", "her", "was", "one", "our", "out", "has", "have", "been",
            "this", "that", "with", "from", "they", "will", "their", "what",
            "about", "which", "would", "into", "based", "also", "more",
            "idea", "ideas", "system", "data", "using", "use", "used",
            "new", "approach", "method", "model", "based", "well",
        }

        for idea in ideas:
            idea_id = idea.get("idea_id", "?")
            text = (
                f"{idea.get('title', '')} {idea.get('summary', '')} "
                f"{idea.get('category', '')}"
            ).lower()
            words = {w for w in re.findall(r"[a-z]\w{2,}", text) if w not in stopwords}
            idea_keywords[idea_id] = words

        # -- Build term → ideas index ------------------------------------
        term_to_ideas: dict[str, set[str]] = defaultdict(set)
        for idea_id, keywords in idea_keywords.items():
            for kw in keywords:
                term_to_ideas[kw].add(idea_id)

        # -- Greedy clustering --------------------------------------------
        remaining: set[str] = set(idea_keywords.keys())
        clusters: list[dict[str, Any]] = []
        cluster_idx = 0

        while remaining and cluster_idx < 100:
            # Find the term that connects the most *unassigned* ideas
            best_group: set[str] = set()
            best_term: str | None = None
            for term, group in term_to_ideas.items():
                candidates = group & remaining
                if len(candidates) > len(best_group):
                    best_group = candidates
                    best_term = term

            if not best_group or len(best_group) < 1:
                break

            # Expand: include any remaining idea sharing >= 2 keywords
            final_group = set(best_group)
            for rid in list(remaining - best_group):
                shared = len(idea_keywords.get(rid, set()) & best_group)
                if shared >= 2:
                    final_group.add(rid)

            cluster_id = f"C{cluster_idx + 1:03d}"
            cluster_name = (
                best_term.replace("_", " ").title()
                if best_term
                else f"Cluster {cluster_id}"
            )

            cluster_ideas_list = [i for i in ideas if i.get("idea_id") in final_group]
            clusters.append(self._build_cluster(
                cluster_id=cluster_id,
                name=cluster_name,
                description=f"Ideas related to '{best_term}'" if best_term else "",
                idea_ids=list(final_group),
                ideas=cluster_ideas_list,
            ))

            remaining -= final_group
            cluster_idx += 1

        # -- Leftover ideas go into a miscellaneous cluster ----------------
        if remaining:
            leftover = [i for i in ideas if i.get("idea_id") in remaining]
            clusters.append(self._build_cluster(
                cluster_id=f"C{cluster_idx + 1:03d}",
                name="Other Ideas",
                description="Ideas that did not fit into other clusters",
                idea_ids=list(remaining),
                ideas=leftover,
            ))

        return clusters

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_json_response(raw: str) -> Any:
        """Extract a JSON value from an LLM response.

        Handles responses wrapped in markdown code blocks (`` ```json … ``` ``)
        as well as bare JSON.
        """
        # 1. Try to extract from markdown code blocks
        block_match = re.search(
            r"```(?:json)?\s*\n?(.*?)\n?```", raw, re.DOTALL
        )
        if block_match:
            candidate = block_match.group(1).strip()
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                pass

        # 2. Find the outermost array
        start = raw.find("[")
        end = raw.rfind("]")
        if start != -1 and end != -1 and end > start:
            candidate = raw[start: end + 1]
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                pass

        # 3. Last resort — parse the whole string
        try:
            return json.loads(raw.strip())
        except json.JSONDecodeError:
            raise ValueError("Could not parse JSON from LLM response")

    @staticmethod
    def _validate_and_enrich(
        raw_clusters: list[dict],
        ideas: list[dict],
    ) -> list[dict]:
        """Validate cluster assignments and enrich with computed metrics."""
        all_idea_ids = {idea.get("idea_id") for idea in ideas if idea.get("idea_id")}
        validated: list[dict[str, Any]] = []
        assigned: set[str] = set()

        for item in raw_clusters:
            candidate_ids = item.get("idea_ids", [])
            valid_ids = [i for i in candidate_ids if i in all_idea_ids]
            if not valid_ids:
                continue
            assigned.update(valid_ids)
            validated.append({
                "cluster_id": item.get("cluster_id", f"C{len(validated) + 1:03d}"),
                "name": item.get("name", "Unnamed Cluster"),
                "description": item.get("description", ""),
                "idea_ids": valid_ids,
            })

        # Assign unassigned ideas to a miscellaneous cluster
        unassigned = all_idea_ids - assigned
        if unassigned:
            validated.append({
                "cluster_id": f"C{len(validated) + 1:03d}",
                "name": "Other Ideas",
                "description": "Miscellaneous ideas that did not fit other clusters",
                "idea_ids": list(unassigned),
            })

        # Enrich with computed metrics
        ideas_by_id = {i.get("idea_id"): i for i in ideas}
        for cluster in validated:
            cluster_ideas = [
                ideas_by_id[iid] for iid in cluster["idea_ids"]
                if iid in ideas_by_id
            ]
            cluster["average_confidence"] = _average_confidence(cluster_ideas)
            cluster["total_support"] = len(cluster_ideas)
            cluster["coherence_score"] = _coherence_score(cluster_ideas)

        return validated

    @staticmethod
    def _build_cluster(
        cluster_id: str,
        name: str,
        description: str,
        idea_ids: list[str],
        ideas: list[dict],
    ) -> dict[str, Any]:
        return {
            "cluster_id": cluster_id,
            "name": name,
            "description": description,
            "idea_ids": idea_ids,
            "average_confidence": _average_confidence(ideas),
            "total_support": len(ideas),
            "coherence_score": _coherence_score(ideas),
        }


# ======================================================================
# Module-level metric helpers (also usable standalone)
# ======================================================================


def _average_confidence(ideas: list[dict]) -> float:
    """Compute the mean *confidence* across a list of idea dicts."""
    if not ideas:
        return 0.0
    scores = [i.get("confidence", 0.0) for i in ideas if i.get("confidence") is not None]
    if not scores:
        return 0.0
    return round(sum(scores) / len(scores), 2)


def _coherence_score(ideas: list[dict]) -> float:
    """Compute cluster coherence as average pairwise Jaccard similarity.

    Uses word-set Jaccard on ``title + summary + category`` for each idea.
    Single-idea clusters are considered perfectly coherent (``1.0``).
    """
    if len(ideas) < 2:
        return 1.0

    texts: list[set[str]] = []
    for idea in ideas:
        text = (
            f"{idea.get('title', '')} {idea.get('summary', '')} "
            f"{idea.get('category', '')}"
        ).lower()
        texts.append(set(re.findall(r"[a-z]\w+", text)))

    pairwise_scores: list[float] = []
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            if not texts[i] or not texts[j]:
                continue
            intersection = texts[i] & texts[j]
            union = texts[i] | texts[j]
            if union:
                pairwise_scores.append(len(intersection) / len(union))

    if not pairwise_scores:
        return 0.5

    avg = sum(pairwise_scores) / len(pairwise_scores)
    return round(max(0.0, min(1.0, avg)), 2)
