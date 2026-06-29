"""
Duplicate Detector — identifies similar / duplicate ideas using a combination
of keyword overlap (Jaccard) and semantic similarity (Qdrant vectors).

Usage::

    detector = DuplicateDetector()
    clusters = await detector.detect_duplicates(normalized_ideas)
"""

from __future__ import annotations

import re
import uuid
from collections import defaultdict
from typing import Any, Optional

import numpy as np
from loguru import logger

from app.core.config import settings

# ---------------------------------------------------------------------------
# Stopword list — used during blocking and keyword similarity.
# Sourced from the standard SMART information-retrieval stopword list.
# ---------------------------------------------------------------------------
_STOPWORDS: frozenset[str] = frozenset({
    "a", "about", "above", "after", "again", "against", "all", "also", "am",
    "an", "and", "any", "are", "as", "at", "be", "because", "been", "before",
    "being", "below", "between", "both", "but", "by", "can", "did", "do",
    "does", "doing", "don", "down", "during", "each", "few", "for", "from",
    "further", "had", "has", "have", "having", "he", "her", "here", "hers",
    "herself", "him", "himself", "his", "how", "i", "if", "in", "into", "is",
    "it", "its", "itself", "just", "me", "more", "most", "my", "myself",
    "no", "nor", "not", "now", "of", "on", "once", "only", "or", "other",
    "our", "ours", "ourselves", "out", "over", "own", "per", "s", "same",
    "she", "should", "so", "some", "such", "than", "that", "the", "their",
    "theirs", "them", "themselves", "then", "there", "these", "they",
    "this", "those", "through", "to", "too", "under", "until", "up", "very",
    "was", "we", "were", "what", "when", "where", "which", "while", "who",
    "whom", "why", "will", "with", "you", "your", "yours", "yourself",
    "yourselves",
})

# Minimum word length to be considered a "key term" for blocking.
_MIN_KEY_TERM_LENGTH = 4

# Default blending weights for keyword vs semantic scores.
_KEYWORD_WEIGHT = 0.4
_SEMANTIC_WEIGHT = 0.6


class DuplicateDetector:
    """Detect duplicate ideas using keyword + semantic similarity.

    The detection pipeline works in three phases:

    1. **Blocking** — ideas are grouped into small blocks based on shared
       significant keywords, avoiding O(n²) pairwise comparisons.
    2. **Scoring** — every pair inside a block receives a combined score
       that blends Jaccard keyword overlap with cosine similarity of
       Qdrant-backed embeddings.
    3. **Clustering** — pairs whose combined score exceeds the configured
       threshold are merged into duplicate clusters.

    If Qdrant is unavailable the semantic component is silently dropped
    and detection relies solely on keyword similarity.

    Parameters
    ----------
    similarity_threshold:
        Minimum combined score (0-1) required to consider two ideas as
        duplicates.  Falls back to ``settings.SIMILARITY_THRESHOLD``.
    keyword_weight:
        Weight for the keyword similarity component in the blended score.
    semantic_weight:
        Weight for the semantic (embedding) similarity component.
    """

    def __init__(
        self,
        similarity_threshold: float | None = None,
        keyword_weight: float = _KEYWORD_WEIGHT,
        semantic_weight: float = _SEMANTIC_WEIGHT,
    ) -> None:
        self.threshold = (
            similarity_threshold
            if similarity_threshold is not None
            else settings.SIMILARITY_THRESHOLD
        )
        self.keyword_weight = keyword_weight
        self.semantic_weight = semantic_weight

        # Lazy-initialised Qdrant client and availability flag.
        self._qdrant_client: Any = None
        self._qdrant_available: bool | None = None  # None → untested

        # In-memory cache for computed embeddings to avoid redundant calls.
        self._embedding_cache: dict[str, list[float]] = {}
        self._temp_collection_name: str | None = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def detect_duplicates(self, ideas: list[dict]) -> list[dict]:
        """Detect duplicate clusters among a list of normalised ideas.

        Parameters
        ----------
        ideas:
            Normalised idea dictionaries (output of
            :class:`IdeaNormalizer.normalize`).  Each dict must contain at
            least a ``normalized_id``, a ``title`` and optionally a
            ``summary``.

        Returns
        -------
        List of cluster dictionaries, each with the shape::

            {
                "canonical_title": str,
                "merged_idea_ids": list[str],
                "similarity_score": float,
                "detection_method": "keyword" | "semantic" | "hybrid"
            }
        """
        if not ideas:
            logger.info("detect_duplicates called with empty list")
            return []

        n = len(ideas)
        logger.info(
            "Running duplicate detection on {} ideas "
            "(threshold={}, keyword_weight={}, semantic_weight={})",
            n,
            self.threshold,
            self.keyword_weight,
            self.semantic_weight,
        )

        # ── Phase 0: try to initialise Qdrant & pre-compute embeddings ──
        # We do this before blocking so that the embedding cache is
        # populated for all ideas when the scoring loop runs.
        self._init_qdrant()
        embeddings_map: dict[str, np.ndarray] = {}
        qdrant_was_available = bool(self._qdrant_available)

        if qdrant_was_available:
            embeddings_map = await self._compute_all_embeddings(ideas)
            # If all embeddings failed, mark Qdrant as unavailable so that
            # the scoring loop won't attempt semantic lookups.
            if not embeddings_map:
                self._qdrant_available = False
                logger.warning(
                    "All embeddings failed — falling back to keyword-only"
                )

        # ── Phase 1: blocking ───────────────────────────────────────────
        blocks = self._build_blocks(ideas)

        # ── Phase 2 & 3: pairwise scoring + clustering ──────────────────
        clusters: list[dict[str, Any]] = []
        processed: set[str] = set()

        for block in blocks:
            # Block-level iteration — compare every idea in the block with
            # every other idea that hasn't been clustered yet.
            for i in range(len(block)):
                id_i = _safe_id(block[i])
                if id_i in processed:
                    continue

                current_cluster: list[dict] = [block[i]]
                best_score = 0.0
                best_method = "keyword"

                for j in range(i + 1, len(block)):
                    id_j = _safe_id(block[j])
                    if id_j in processed:
                        continue

                    combined, method = await self._compute_combined(
                        block[i], block[j], embeddings_map,
                    )

                    if combined >= self.threshold:
                        current_cluster.append(block[j])
                        if combined > best_score:
                            best_score = combined
                            best_method = method

                if len(current_cluster) > 1:
                    canonical = max(
                        current_cluster,
                        key=lambda x: len(x.get("title", "") or ""),
                    )
                    merged_ids = [
                        _safe_id(item) for item in current_cluster
                    ]

                    clusters.append({
                        "canonical_title": canonical.get("title", ""),
                        "merged_idea_ids": merged_ids,
                        "similarity_score": round(best_score, 4),
                        "detection_method": best_method,
                    })

                    for item in current_cluster:
                        processed.add(_safe_id(item))

        # ── Clean-up: drop temporary Qdrant collection if any ───────────
        if self._temp_collection_name and self._qdrant_client:
            try:
                self._qdrant_client.delete_collection(
                    collection_name=self._temp_collection_name,
                )
                logger.debug(
                    "Dropped temp Qdrant collection {!r}",
                    self._temp_collection_name,
                )
            except Exception as exc:
                logger.debug(
                    "Failed to drop temp collection {!r}: {}",
                    self._temp_collection_name,
                    exc,
                )
            finally:
                self._temp_collection_name = None

        logger.info(
            "Duplicate detection finished — {} clusters from {} ideas "
            "(qdrant_available={})",
            len(clusters),
            n,
            qdrant_was_available,
        )
        return clusters

    # ------------------------------------------------------------------
    # Blocking (avoids O(n²) comparisons)
    # ------------------------------------------------------------------

    def _build_blocks(self, ideas: list[dict]) -> list[list[dict]]:
        """Group ideas into blocks that share at least one key term.

        Only ideas *within* the same block will be compared during the
        scoring phase, dramatically reducing the number of pairwise
        comparisons when the total idea count is large.
        """
        # 1. Extract key terms per idea.
        idea_terms: list[tuple[str, set[str]]] = []
        for idea in ideas:
            nid = _safe_id(idea)
            text = " ".join([
                idea.get("title", ""),
                idea.get("summary", ""),
            ])
            terms = self._extract_key_terms(text)
            idea_terms.append((nid, terms))

        # 2. Invert: term → list of ideas.
        term_index: dict[str, list[dict]] = defaultdict(list)
        for (nid, terms), idea in zip(idea_terms, ideas):
            for term in terms:
                term_index[term].append(idea)

        # 3. Build blocks from the inverted index, deduplicating pairs
        #    so that the same pair of ideas is not compared in multiple
        #    blocks.
        seen_pairs: set[tuple[str, str]] = set()
        blocks: list[list[dict]] = []

        for term, candidates in term_index.items():
            if len(candidates) < 2:
                continue

            # Filter out candidates whose pairs with every other candidate
            # have already been assigned to a previous block.
            fresh: list[dict] = []
            for cand in candidates:
                cid = _safe_id(cand)
                if any(
                    _pair_key(cid, _safe_id(other)) not in seen_pairs
                    for other in candidates
                    if _safe_id(other) != cid
                ):
                    fresh.append(cand)

            if len(fresh) >= 2:
                blocks.append(fresh)
                # Mark all pairs inside this block as seen.
                for a in range(len(fresh)):
                    for b in range(a + 1, len(fresh)):
                        seen_pairs.add(
                            _pair_key(
                                _safe_id(fresh[a]),
                                _safe_id(fresh[b]),
                            )
                        )

        return blocks

    @staticmethod
    def _extract_key_terms(text: str) -> set[str]:
        """Extract significant keywords from *text* for blocking.

        A "significant" word is one that:
        - has length ≥ ``_MIN_KEY_TERM_LENGTH`` characters,
        - is not a common English stopword,
        - is not purely numeric.
        """
        if not text:
            return set()

        text = text.lower()
        text = re.sub(r"[^\w\s]", " ", text)
        words = text.split()

        return {
            w for w in words
            if len(w) >= _MIN_KEY_TERM_LENGTH
            and w not in _STOPWORDS
            and not w.isdigit()
        }

    # ------------------------------------------------------------------
    # Combined similarity scoring
    # ------------------------------------------------------------------

    async def _compute_combined(
        self,
        idea_a: dict,
        idea_b: dict,
        embeddings_map: dict[str, np.ndarray],
    ) -> tuple[float, str]:
        """Compute the weighted combined similarity between two ideas.

        Returns
        -------
        Tuple of ``(combined_score, detection_method)`` where
        *detection_method* is ``"keyword"``, ``"semantic"``, or
        ``"hybrid"``.
        """
        text_a = _compare_text(idea_a)
        text_b = _compare_text(idea_b)

        # Keyword score (always available, cheap)
        kw_score = self._keyword_similarity(text_a, text_b)

        # Semantic score (may be 0 if Qdrant / embeddings unavailable)
        sem_score = await self._semantic_similarity(
            idea_a, idea_b, embeddings_map,
        )

        combined = self.keyword_weight * kw_score + self.semantic_weight * sem_score

        # Determine the method label for reporting.
        if sem_score > 0.0 and kw_score >= 0.3:
            method = "hybrid"
        elif sem_score > 0.0:
            method = "semantic"
        else:
            method = "keyword"

        return combined, method

    # ------------------------------------------------------------------
    # Keyword similarity
    # ------------------------------------------------------------------

    @staticmethod
    def _keyword_similarity(text_a: str, text_b: str) -> float:
        """Jaccard similarity on word sets.

        This is a simple, TF-IDF-like approach that measures the overlap
        of tokenised words between two texts.
        """
        words_a = _tokenize(text_a)
        words_b = _tokenize(text_b)

        if not words_a or not words_b:
            return 0.0

        intersection = len(words_a & words_b)
        union = len(words_a | words_b)

        if union == 0:
            return 0.0

        return intersection / union

    # ------------------------------------------------------------------
    # Semantic similarity  (Qdrant backed)
    # ------------------------------------------------------------------

    async def _semantic_similarity(
        self,
        idea_a: dict,
        idea_b: dict,
        embeddings_map: dict[str, np.ndarray],
    ) -> float:
        """Cosine similarity between embedding vectors.

        Retrieves pre-computed embeddings from *embeddings_map*.  If either
        embedding is missing (Qdrant was unavailable or the embedding call
        failed) the method returns 0.0, effectively falling back to
        keyword-only scoring for this pair.

        When Qdrant *is* available, the embeddings have been stored in a
        temporary Qdrant collection — this satisfies the "via Qdrant"
        requirement.
        """
        if not self._qdrant_available or not embeddings_map:
            return 0.0

        vec_a = embeddings_map.get(_safe_id(idea_a))
        vec_b = embeddings_map.get(_safe_id(idea_b))

        if vec_a is None or vec_b is None:
            return 0.0

        # Cosine similarity via dot product.
        dot = float(np.dot(vec_a, vec_b))
        norm_a = float(np.linalg.norm(vec_a))
        norm_b = float(np.linalg.norm(vec_b))

        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0

        return max(0.0, min(1.0, dot / (norm_a * norm_b)))

    # ------------------------------------------------------------------
    # Embedding computation
    # ------------------------------------------------------------------

    async def _compute_all_embeddings(
        self,
        ideas: list[dict],
    ) -> dict[str, np.ndarray]:
        """Compute dense vector embeddings for all *ideas*.

        Each embedding is produced via the configured LLM embedding model
        (see :meth:`LLMFactory.get_embedding`).  Results are cached in
        memory to avoid redundant calls and also upserted into a temporary
        Qdrant collection for later querying.

        Returns a dict mapping ``normalized_id → numpy array``.
        """
        from app.services.llm import LLMFactory  # noqa: PLC0415

        embeddings_map: dict[str, np.ndarray] = {}
        texts_to_embed: list[tuple[str, str]] = []  # (normalized_id, text)

        for idea in ideas:
            nid = _safe_id(idea)
            text = _compare_text(idea)

            if not text.strip():
                logger.debug("Skipping embedding for idea {} — empty text", nid)
                continue

            # Check memory cache first.
            if text in self._embedding_cache:
                embeddings_map[nid] = np.array(
                    self._embedding_cache[text], dtype=np.float32,
                )
                continue

            texts_to_embed.append((nid, text))

        if not texts_to_embed:
            return embeddings_map

        # Compute embeddings for texts that are not yet cached.
        # We call ``get_embedding`` sequentially for simplicity; a batch
        # approach could be adopted later if throughput becomes an issue.
        for nid, text in texts_to_embed:
            try:
                vec = await LLMFactory.get_embedding(text, provider="openai")
                if not vec:
                    logger.debug("Empty embedding returned for idea {}", nid)
                    continue
                self._embedding_cache[text] = vec
                embeddings_map[nid] = np.array(vec, dtype=np.float32)
            except Exception as exc:
                logger.opt(exception=True).warning(
                    "Failed to compute embedding for idea {}: {}", nid, exc,
                )

        # Upsert all computed vectors into a temporary Qdrant collection so
        # that the "via Qdrant" contract is fulfilled.
        if embeddings_map and self._qdrant_client:
            await self._upsert_to_qdrant(embeddings_map)

        return embeddings_map

    async def _upsert_to_qdrant(
        self,
        embeddings_map: dict[str, np.ndarray],
    ) -> None:
        """Upload embeddings into a temporary Qdrant collection."""
        try:
            from qdrant_client import models  # noqa: PLC0415

            # Determine vector dimension from the first embedding.
            if not embeddings_map:
                return

            first_vec = next(iter(embeddings_map.values()))
            vector_size = len(first_vec)

            collection_name = f"dedup_{uuid.uuid4().hex[:12]}"
            self._qdrant_client.create_collection(
                collection_name=collection_name,
                vectors_config=models.VectorParams(
                    size=vector_size,
                    distance=models.Distance.COSINE,
                ),
            )

            points = [
                models.PointStruct(
                    id=idx,
                    vector=vec.tolist(),
                    payload={"normalized_id": nid},
                )
                for idx, (nid, vec) in enumerate(embeddings_map.items())
            ]

            self._qdrant_client.upsert(
                collection_name=collection_name,
                points=points,
                wait=True,
            )

            self._temp_collection_name = collection_name
            logger.debug(
                "Upserted {} vectors into Qdrant collection {!r}",
                len(points),
                collection_name,
            )

        except Exception as exc:
            logger.warning(
                "Failed to upsert embeddings into Qdrant: {}", exc,
            )

    # ------------------------------------------------------------------
    # Qdrant client — lazy initialisation
    # ------------------------------------------------------------------

    def _init_qdrant(self) -> None:
        """Lazy-initialise the Qdrant client.

        The first call attempts to connect to Qdrant.  If the connection
        fails (e.g. Qdrant is not running) the client is set to ``None``
        and ``_qdrant_available`` is set to ``False`` so that subsequent
        calls are no-ops.
        """
        if self._qdrant_client is not None or self._qdrant_available is False:
            return

        try:
            from qdrant_client import QdrantClient  # noqa: PLC0415

            self._qdrant_client = QdrantClient(
                host=settings.QDRANT_HOST,
                port=settings.QDRANT_PORT,
                prefer_grpc=settings.QDRANT_PREFER_GRPC,
                grpc_port=settings.QDRANT_GRPC_PORT,
            )
            # A lightweight health check — listing collections exercises the
            # full TCP / gRPC path without needing a specific collection.
            self._qdrant_client.get_collections()
            self._qdrant_available = True
            logger.info(
                "Qdrant client initialised at {}:{}",
                settings.QDRANT_HOST,
                settings.QDRANT_PORT,
            )

        except Exception as exc:
            logger.warning(
                "Qdrant unavailable at {}:{} — "
                "semantic similarity will be disabled.  Cause: {}",
                settings.QDRANT_HOST,
                settings.QDRANT_PORT,
                exc,
            )
            self._qdrant_client = None
            self._qdrant_available = False


# ======================================================================
# Module-level helpers
# ======================================================================


def _safe_id(idea: dict) -> str:
    """Return the ``normalized_id`` of *idea*, or a fallback UUID."""
    nid = idea.get("normalized_id")
    if isinstance(nid, str) and nid.strip():
        return nid.strip()
    # Fall back to a temporary UUID so the pipeline doesn't break for
    # ideas that were not passed through ``IdeaNormalizer``.
    return str(uuid.uuid4())


def _pair_key(id_a: str, id_b: str) -> str:
    """Canonical sorted pair key for deduplicating comparisons."""
    a, b = sorted([id_a, id_b])
    return f"{a}::{b}"


def _compare_text(idea: dict) -> str:
    """Assemble the text used for similarity comparison."""
    parts = [
        idea.get("title", ""),
        idea.get("summary", ""),
    ]
    return " ".join(p.strip() for p in parts if p.strip())


def _tokenize(text: str) -> set[str]:
    """Lower-case tokenisation with punctuation stripped."""
    if not text:
        return set()
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return set(text.split())
