from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from app.core.config import settings
from app.services.llm import LLMFactory
from app.services.llm.base import LLMConfig
from loguru import logger
from typing import List, Dict, Any

class LongTermMemory:
    """Manages long-term experience memory by vector-indexing completed session outcomes in Qdrant."""

    def __init__(self):
        try:
            self.client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
            self.collection_name = "long_term_memories"
            self._init_collection()
        except Exception as e:
            logger.warning(f"Failed to connect to Qdrant. Long-term memory running in disabled mode: {e}")
            self.client = None

    def _init_collection(self):
        try:
            # Check if collection exists, if not create it with 1536 dim (for OpenAI/custom embeddings)
            collections = self.client.get_collections()
            exist = any(c.name == self.collection_name for c in collections.collections)
            if not exist:
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(size=1536, distance=Distance.COSINE)
                )
                logger.info(f"Qdrant long_term_memories collection created successfully.")
        except Exception as e:
            logger.error(f"Error checking/creating Qdrant collection: {e}")

    async def save_session_memory(self, session_id: str, prompt: str, summary: str):
        """Indexes the finished session summary into Qdrant."""
        if not self.client:
            return
            
        try:
            config = LLMConfig(model=settings.LLM_DEFAULT_MODEL, temperature=0.0)
            provider = LLMFactory.create(settings.LLM_DEFAULT_PROVIDER, config)
            
            # Embed user prompt and summary
            text_to_embed = f"Session: {prompt}\nSummary: {summary}"
            embedding = await provider.get_embedding(text_to_embed)
            
            # Generate deterministic UUID-like hashing for key
            import hashlib
            import uuid
            hashed_id = uuid.UUID(bytes=hashlib.md5(session_id.encode('utf-8')).digest())
            
            self.client.upsert(
                collection_name=self.collection_name,
                points=[
                    PointStruct(
                        id=str(hashed_id),
                        vector=embedding,
                        payload={
                            "session_id": session_id,
                            "prompt": prompt,
                            "summary": summary
                        }
                    )
                ]
            )
            logger.info(f"Session {session_id} summary indexed into Qdrant long term memory.")
        except Exception as e:
            logger.error(f"Failed to index session memory in Qdrant: {e}")

    async def recall_related_insights(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        """Finds related summaries from past sessions using Qdrant vector similarity."""
        if not self.client:
            return []
            
        try:
            config = LLMConfig(model=settings.LLM_DEFAULT_MODEL, temperature=0.0)
            provider = LLMFactory.create(settings.LLM_DEFAULT_PROVIDER, config)
            
            query_vector = await provider.get_embedding(query)
            
            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=limit
            )
            
            insights = []
            for r in results:
                if r.score >= 0.60:  # Similarity threshold
                    insights.append({
                        "session_id": r.payload["session_id"],
                        "prompt": r.payload["prompt"],
                        "summary": r.payload["summary"],
                        "similarity": r.score
                    })
            return insights
        except Exception as e:
            logger.error(f"Error searching long-term memories in Qdrant: {e}")
            return []

# Singleton instance
long_term_memory = LongTermMemory()
