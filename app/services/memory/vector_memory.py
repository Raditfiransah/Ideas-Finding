from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from app.core.config import settings
from loguru import logger
from typing import List, Optional

class VectorMemoryService:
    """Service for interacting with Qdrant Vector DB to index and search ideas."""

    def __init__(self):
        # In a Docker-compose environment, QDRANT_HOST will resolve to "qdrant"
        self.client = QdrantClient(
            host=settings.QDRANT_HOST,
            port=settings.QDRANT_PORT
        )
        self.collection_name = "ideas"

    def _ensure_collection(self, vector_size: int):
        """Checks if collection exists; if not, creates it with correct dimension size."""
        try:
            if not self.client.collection_exists(self.collection_name):
                logger.info(f"Creating Qdrant collection '{self.collection_name}' with size {vector_size}")
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=vector_size,
                        distance=Distance.COSINE
                    )
                )
        except Exception as e:
            logger.error(f"Error ensuring Qdrant collection: {e}")

    async def store_idea(self, idea_id: str, text: str, embedding: List[float], payload: dict):
        """Indexes an idea with its vector representation and associated metadata."""
        try:
            self._ensure_collection(len(embedding))
            point = PointStruct(
                id=idea_id,
                vector=embedding,
                payload={
                    "text": text,
                    **payload
                }
            )
            self.client.upsert(
                collection_name=self.collection_name,
                points=[point]
            )
            logger.info(f"Successfully stored idea {idea_id} in Qdrant")
        except Exception as e:
            logger.error(f"Failed to store idea {idea_id} in Qdrant: {e}")

    async def search_similar_ideas(
        self,
        embedding: List[float],
        limit: int = 5,
        threshold: float = 0.70
    ) -> List[dict]:
        """Searches for ideas matching the query vector above a similarity threshold."""
        try:
            self._ensure_collection(len(embedding))
            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=embedding,
                limit=limit,
                score_threshold=threshold
            )
            return [
                {
                    "idea_id": str(res.id),
                    "score": res.score,
                    "text": res.payload.get("text", ""),
                    "payload": res.payload
                }
                for res in results
            ]
        except Exception as e:
            logger.error(f"Qdrant search failed: {e}")
            return []

    async def delete_session_ideas(self, session_id: str):
        """Cleans up all indexed ideas associated with a particular session."""
        try:
            if self.client.collection_exists(self.collection_name):
                # Filter payload where session_id matches
                self.client.delete(
                    collection_name=self.collection_name,
                    points_selector={"filter": {"must": [{"key": "session_id", "match": {"value": session_id}}]}}
                )
                logger.info(f"Cleaned up vectors for session {session_id}")
        except Exception as e:
            logger.error(f"Failed to delete session vectors: {e}")

# Singleton service instance
vector_memory = VectorMemoryService()
