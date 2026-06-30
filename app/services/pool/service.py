from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.db.models.session import IdeaModel
from app.services.pool.normalizer import IdeaNormalizer
from app.services.memory.vector_memory import vector_memory
from app.services.llm import LLMFactory
from app.services.llm.base import LLMConfig
from app.core.config import settings
from typing import List, Dict, Any
from uuid import UUID
from loguru import logger

class PoolService:
    """Manages the append-only Shared Knowledge Pool database interactions."""

    async def add_idea(
        self,
        db: AsyncSession,
        session_id: UUID,
        agent_id: str,
        title: str,
        content: str,
        confidence: float,
        metadata: Dict[str, Any] = None,
        agent_type: str = None
    ) -> IdeaModel:
        """Saves a single idea to PostgreSQL, extracts keywords, generates embedding, and indexes in Qdrant."""
        cleaned_content = IdeaNormalizer.normalize_text(content)
        keywords = IdeaNormalizer.extract_keywords(cleaned_content)
        
        # Prepare metadata
        meta_dict = metadata or {}
        meta_dict["keywords"] = keywords
        
        # Build ORM model
        idea_db = IdeaModel(
            session_id=session_id,
            agent_id=agent_id,
            agent_type=agent_type,
            title=title,
            content=cleaned_content,
            confidence=confidence,
            raw_output={"keywords": keywords, **meta_dict}
        )
        
        db.add(idea_db)
        await db.flush() # Flushes to database to populate idea_db.id
        
        # Generate embedding using default LLM Provider
        try:
            config = LLMConfig(
                model=settings.LLM_DEFAULT_MODEL,
                temperature=0.0,
                timeout=10
            )
            provider = LLMFactory.create(settings.LLM_DEFAULT_PROVIDER, config)
            text_to_embed = f"{title}\n{cleaned_content}"
            embedding = await provider.get_embedding(text_to_embed)
            
            # Store in Qdrant Vector Memory
            await vector_memory.store_idea(
                idea_id=str(idea_db.id),
                text=text_to_embed,
                embedding=embedding,
                payload={
                    "session_id": str(session_id),
                    "agent_id": agent_id,
                    "title": title
                }
            )
        except Exception as e:
            logger.warning(f"Could not generate/store vector embedding for idea: {e}")
            
        return idea_db

    async def get_session_ideas(self, db: AsyncSession, session_id: UUID) -> List[IdeaModel]:
        """Retrieves all ideas generated within a specific deliberation session."""
        stmt = select(IdeaModel).where(IdeaModel.session_id == session_id)
        result = await db.execute(stmt)
        return list(result.scalars().all())

# Singleton service instance
pool_service = PoolService()
