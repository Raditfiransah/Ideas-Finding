"""
Text embedding service with multi-provider support and caching.

Supports OpenAI, Ollama, and LM Studio embedding providers with automatic
fallback to mock embeddings when the provider is unavailable.
"""

from __future__ import annotations

import hashlib
import math
from typing import Optional

from loguru import logger

from app.core.config import settings


class EmbeddingService:
    """Generate text embeddings using configurable providers.

    Usage::

        svc = EmbeddingService(provider="openai")
        vec = await svc.embed("Hello world")
        vecs = await svc.embed_batch(["Hello", "World"])

    Features:
        - Multi-provider support (openai, ollama, lm_studio)
        - LRU cache with configurable size
        - Mock fallback when provider call fails
    """

    def __init__(
        self,
        provider: str = "openai",
        cache_size: int = 1000,
    ) -> None:
        self.provider = provider.lower()
        self._cache: dict[str, list[float]] = {}
        self._cache_order: list[str] = []
        self._cache_maxsize = cache_size
        self._dimension = self._get_default_dimension()

    # ── Public API ─────────────────────────────────────────────────────────

    async def embed(self, text: str) -> list[float]:
        """Generate an embedding vector for *text*.

        Uses an LRU cache to avoid redundant API calls.
        """
        cache_key = self._make_cache_key(text)
        if cache_key in self._cache:
            self._touch_cache(cache_key)
            return self._cache[cache_key]

        vector = await self._embed_impl(text)
        self._set_cache(cache_key, vector)
        return vector

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts.

        For providers that support batching (OpenAI) this is more efficient
        than calling ``embed()`` in a loop.
        """
        # Check cache first
        uncached: list[tuple[int, str]] = []
        results: list[Optional[list[float]]] = [None] * len(texts)

        for i, text in enumerate(texts):
            key = self._make_cache_key(text)
            if key in self._cache:
                self._touch_cache(key)
                results[i] = self._cache[key]
            else:
                uncached.append((i, text))

        if not uncached:
            return [r for r in results if r is not None]  # type: ignore[return-value]

        # Batch-embed uncached texts
        uncached_texts = [t for _, t in uncached]
        vectors = await self._embed_batch_impl(uncached_texts)

        for (i, text), vec in zip(uncached, vectors):
            key = self._make_cache_key(text)
            self._set_cache(key, vec)
            results[i] = vec

        return [r for r in results if r is not None]  # type: ignore[return-value]

    async def cosine_similarity(
        self, vec_a: list[float], vec_b: list[float]
    ) -> float:
        """Compute cosine similarity between two vectors."""
        if len(vec_a) != len(vec_b):
            logger.warning(
                "Vector dimension mismatch: {} vs {}",
                len(vec_a),
                len(vec_b),
            )
            return 0.0
        dot = sum(ai * bi for ai, bi in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(ai * ai for ai in vec_a))
        norm_b = math.sqrt(sum(bi * bi for bi in vec_b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    async def get_dimension(self) -> int:
        """Return the vector dimension for the current provider."""
        return self._dimension

    async def clear_cache(self) -> None:
        """Clear the embedding LRU cache."""
        self._cache.clear()
        self._cache_order.clear()

    # ── Internal helpers ───────────────────────────────────────────────────

    def _make_cache_key(self, text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def _touch_cache(self, key: str) -> None:
        if key in self._cache_order:
            self._cache_order.remove(key)
        self._cache_order.append(key)

    def _set_cache(self, key: str, vector: list[float]) -> None:
        if len(self._cache) >= self._cache_maxsize:
            oldest = self._cache_order.pop(0)
            self._cache.pop(oldest, None)
        self._cache[key] = vector
        self._cache_order.append(key)

    def _get_default_dimension(self) -> int:
        """Return the expected vector dimension for the configured provider."""
        dims = {
            "openai": 1536,
            "ollama": 768,
            "lm_studio": 768,
        }
        return dims.get(self.provider, 768)

    async def _embed_impl(self, text: str) -> list[float]:
        """Actual embedding implementation per provider."""
        if self.provider == "openai":
            return await self._embed_openai(text)
        elif self.provider == "ollama":
            return await self._embed_ollama(text)
        elif self.provider == "lm_studio":
            return await self._embed_lm_studio(text)
        else:
            logger.warning(
                "Unknown embedding provider {!r}, using mock", self.provider
            )
            return self._mock_embedding(text)

    async def _embed_batch_impl(
        self, texts: list[str]
    ) -> list[list[float]]:
        """Batch embedding implementation."""
        if self.provider == "openai":
            return await self._embed_openai_batch(texts)
        elif self.provider in ("ollama", "lm_studio"):
            # Fall back to sequential for providers without batch API
            return [await self._embed_impl(t) for t in texts]
        else:
            return [self._mock_embedding(t) for t in texts]

    # ── Provider implementations ───────────────────────────────────────────

    async def _embed_openai(self, text: str) -> list[float]:
        """Embed via OpenAI API."""
        if not settings.OPENAI_API_KEY:
            logger.debug("OPENAI_API_KEY not set, using mock embedding")
            return self._mock_embedding(text)
        try:
            import openai

            client = openai.AsyncOpenAI(
                api_key=settings.OPENAI_API_KEY,
                base_url=settings.OPENAI_BASE_URL,
            )
            response = await client.embeddings.create(
                model=settings.OPENAI_EMBEDDING_MODEL,
                input=text,
            )
            return response.data[0].embedding  # type: ignore[return-value]
        except Exception as exc:
            logger.warning("OpenAI embedding failed: {}", exc)
            return self._mock_embedding(text)

    async def _embed_openai_batch(
        self, texts: list[str]
    ) -> list[list[float]]:
        """Batch embed via OpenAI API."""
        if not settings.OPENAI_API_KEY:
            return [self._mock_embedding(t) for t in texts]
        try:
            import openai

            client = openai.AsyncOpenAI(
                api_key=settings.OPENAI_API_KEY,
                base_url=settings.OPENAI_BASE_URL,
            )
            response = await client.embeddings.create(
                model=settings.OPENAI_EMBEDDING_MODEL,
                input=texts,
            )
            # Sort by index to maintain order
            sorted_data = sorted(
                response.data, key=lambda d: d.index  # type: ignore[arg-type]
            )
            return [d.embedding for d in sorted_data]
        except Exception as exc:
            logger.warning("OpenAI batch embedding failed: {}", exc)
            return [self._mock_embedding(t) for t in texts]

    async def _embed_ollama(self, text: str) -> list[float]:
        """Embed via Ollama API (OpenAI-compatible)."""
        try:
            import openai

            client = openai.AsyncOpenAI(
                api_key="ollama",
                base_url=settings.OLLAMA_BASE_URL,
            )
            response = await client.embeddings.create(
                model=settings.OLLAMA_EMBEDDING_MODEL,
                input=text,
            )
            return response.data[0].embedding  # type: ignore[return-value]
        except Exception as exc:
            logger.warning("Ollama embedding failed: {}", exc)
            return self._mock_embedding(text)

    async def _embed_lm_studio(self, text: str) -> list[float]:
        """Embed via LM Studio API (OpenAI-compatible)."""
        try:
            import openai

            client = openai.AsyncOpenAI(
                api_key="lm-studio",
                base_url=settings.LM_STUDIO_BASE_URL,
            )
            response = await client.embeddings.create(
                model=settings.LM_STUDIO_MODEL,
                input=text,
            )
            return response.data[0].embedding  # type: ignore[return-value]
        except Exception as exc:
            logger.warning("LM Studio embedding failed: {}", exc)
            return self._mock_embedding(text)

    # ── Mock fallback ──────────────────────────────────────────────────────

    def _mock_embedding(self, text: str) -> list[float]:
        """Generate a deterministic mock embedding.

        Uses a hash of the text to produce a consistent vector for the same
        input, which is useful for caching and testing.
        """
        seed = hashlib.sha256(text.encode()).digest()
        dim = self._dimension
        vec = [(seed[i % 32] / 255.0) * 2 - 1 for i in range(dim)]
        # Normalize
        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0:
            vec = [v / norm for v in vec]
        return vec
