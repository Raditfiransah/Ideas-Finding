"""
Qdrant vector-database client manager with in-memory fallback.

Provides a singleton-style async Qdrant client that can create collections,
index vectors, and perform semantic searches.  If the Qdrant service is
unavailable the manager degrades to an in-memory dict-based store so the
application remains functional.
"""

from __future__ import annotations

from typing import Any, Optional
from uuid import uuid4

from loguru import logger

from app.core.config import settings


class QdrantManager:
    """Async Qdrant client wrapper with connection management and fallback."""

    def __init__(self) -> None:
        self._client: Any = None
        self._available: bool = False
        self._collections: dict[str, dict[str, Any]] = {}

    async def init(self) -> None:
        """Create the async Qdrant client and verify connectivity."""
        try:
            from qdrant_client import AsyncQdrantClient

            if settings.QDRANT_PREFER_GRPC:
                self._client = AsyncQdrantClient(
                    host=settings.QDRANT_HOST,
                    port=settings.QDRANT_PORT,
                    grpc_port=settings.QDRANT_GRPC_PORT,
                    prefer_grpc=True,
                )
            else:
                self._client = AsyncQdrantClient(
                    host=settings.QDRANT_HOST,
                    port=settings.QDRANT_PORT,
                )

            await self._client.get_collections()
            self._available = True
            logger.info("Qdrant connection established: {}:{}", settings.QDRANT_HOST, settings.QDRANT_PORT)
        except Exception as exc:
            logger.warning("Qdrant unavailable — falling back to in-memory vector store: {}", exc)
            self._available = False

    async def close(self) -> None:
        """Close the Qdrant client and release resources."""
        if self._client is not None:
            try:
                await self._client.close()
            except Exception:
                pass
        self._available = False
        logger.info("Qdrant connection closed")

    async def ping(self) -> bool:
        """Return True if Qdrant is reachable."""
        if not self._available or self._client is None:
            return False
        try:
            await self._client.get_collections()
            return True
        except Exception:
            return False

    async def collection_exists(self, collection_name: str) -> bool:
        """Check whether a collection exists."""
        if self._available and self._client is not None:
            try:
                collections = await self._client.get_collections()
                return any(c.name == collection_name for c in collections.collections)
            except Exception as exc:
                logger.warning("Qdrant collection_exists failed: {}", exc)
        return collection_name in self._collections

    async def create_collection(self, collection_name: str, vector_size: int = 1536, distance: str = "Cosine") -> bool:
        """Create a new collection."""
        if await self.collection_exists(collection_name):
            return True
        if self._available and self._client is not None:
            try:
                from qdrant_client.models import Distance, VectorParams
                await self._client.create_collection(
                    collection_name=collection_name,
                    vectors_config=VectorParams(size=vector_size, distance=Distance[distance.upper()]),
                )
                logger.info("Qdrant collection created: {}", collection_name)
                return True
            except Exception as exc:
                logger.warning("Qdrant create_collection failed: {}", exc)
        self._collections[collection_name] = {}
        return True

    async def delete_collection(self, collection_name: str) -> bool:
        """Delete a collection and all its points."""
        if self._available and self._client is not None:
            try:
                await self._client.delete_collection(collection_name)
                return True
            except Exception as exc:
                logger.warning("Qdrant delete_collection failed: {}", exc)
        self._collections.pop(collection_name, None)
        return True

    async def recreate_collection(self, collection_name: str, vector_size: int = 1536, distance: str = "Cosine") -> bool:
        """Drop and re-create a collection."""
        await self.delete_collection(collection_name)
        return await self.create_collection(collection_name, vector_size, distance)

    async def get_collection_info(self, collection_name: str) -> dict[str, Any]:
        """Return collection statistics."""
        if self._available and self._client is not None:
            try:
                info = await self._client.get_collection(collection_name)
                return {"name": collection_name, "vectors_count": info.vectors_count, "status": str(info.status)}
            except Exception as exc:
                logger.warning("Qdrant get_collection_info failed: {}", exc)
        coll = self._collections.get(collection_name, {})
        return {"name": collection_name, "vectors_count": len(coll), "status": "in_memory"}

    async def upsert(self, collection_name: str, points: list[dict[str, Any]]) -> int:
        """Insert or update points."""
        if not points:
            return 0
        if self._available and self._client is not None:
            try:
                from qdrant_client.models import PointStruct
                qdrant_points = []
                for pt in points:
                    qdrant_points.append(PointStruct(id=pt.get("id", str(uuid4())), vector=pt["vector"], payload=pt.get("payload", {})))
                result = await self._client.upsert(collection_name=collection_name, points=qdrant_points)
                return result.status
            except Exception as exc:
                logger.warning("Qdrant upsert failed: {}", exc)
        if collection_name not in self._collections:
            self._collections[collection_name] = {}
        for pt in points:
            point_id = pt.get("id", str(uuid4()))
            self._collections[collection_name][point_id] = {"vector": pt["vector"], "payload": pt.get("payload", {})}
        return len(points)

    async def search(self, collection_name: str, vector: list[float], limit: int = 10, score_threshold: Optional[float] = None) -> list[dict[str, Any]]:
        """Search for points closest to the query vector."""
        if self._available and self._client is not None:
            try:
                from qdrant_client.models import SearchParams
                hits = await self._client.search(
                    collection_name=collection_name,
                    query_vector=vector,
                    limit=limit,
                    search_params=SearchParams(hnsw_ef=128, exact=False),
                    score_threshold=score_threshold,
                )
                return [{"id": str(h.id), "score": h.score, "payload": h.payload} for h in hits]
            except Exception as exc:
                logger.warning("Qdrant search failed: {}", exc)
        import math
        coll = self._collections.get(collection_name, {})
        if not coll:
            return []
        def cosine_sim(a, b):
            dot = sum(ai * bi for ai, bi in zip(a, b))
            norm_a = math.sqrt(sum(ai * ai for ai in a))
            norm_b = math.sqrt(sum(bi * bi for bi in b))
            return dot / (norm_a * norm_b) if norm_a and norm_b else 0.0
        scored = []
        for point_id, point_data in coll.items():
            score = cosine_sim(vector, point_data["vector"])
            if score_threshold is None or score >= score_threshold:
                scored.append({"id": point_id, "score": score, "payload": point_data.get("payload", {})})
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:limit]

    async def scroll(self, collection_name: str, limit: int = 100, offset: Optional[str] = None) -> tuple[list[dict[str, Any]], Optional[str]]:
        """Scroll through points in a collection (for pagination)."""
        if self._available and self._client is not None:
            try:
                records, next_offset = await self._client.scroll(collection_name=collection_name, limit=limit, offset=offset)
                points = [{"id": str(r.id), "vector": r.vector, "payload": r.payload} for r in records]
                return points, str(next_offset) if next_offset else None
            except Exception as exc:
                logger.warning("Qdrant scroll failed: {}", exc)
        coll = self._collections.get(collection_name, {})
        all_ids = list(coll.keys())
        start = 0
        if offset is not None and offset in all_ids:
            start = all_ids.index(offset) + 1
        selected = all_ids[start: start + limit]
        points = [{"id": pid, "vector": coll[pid]["vector"], "payload": coll[pid].get("payload", {})} for pid in selected]
        next_offset = all_ids[start + limit] if start + limit < len(all_ids) else None
        return points, next_offset

    async def delete_points(self, collection_name: str, point_ids: list[str]) -> int:
        """Delete specific points by ID."""
        removed = 0
        if self._available and self._client is not None:
            try:
                await self._client.delete(collection_name=collection_name, points_selector=point_ids)
                removed = len(point_ids)
            except Exception as exc:
                logger.warning("Qdrant delete_points failed: {}", exc)
        coll = self._collections.get(collection_name, {})
        for pid in point_ids:
            if pid in coll:
                del coll[pid]
                removed += 1
        return removed
