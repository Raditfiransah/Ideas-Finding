from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models.session import IdeaModel, FusionModel
from app.services.llm import LLMFactory
from app.services.llm.base import LLMConfig
from app.core.config import settings
from pydantic import BaseModel, Field
from typing import List
from uuid import UUID
from loguru import logger

class FusionResultSchema(BaseModel):
    title: str = Field(description="Synthesized title of the fused solution")
    description: str = Field(description="Detailed overview of the combined solution")
    how_combined: str = Field(description="Explanation of how the source ideas were merged and reconciled")
    strengths: List[str] = Field(description="Core advantages of this combined solution")
    weaknesses: List[str] = Field(description="Remaining trade-offs or weak points of this solution")
    confidence: float = Field(description="Calculated overall feasibility/confidence (0.0 to 1.0)", ge=0.0, le=1.0)

class FusionService:
    """Combines multiple high-scoring ideas into synthesized solutions using structural LLM reasoning."""

    async def fuse_ideas(
        self,
        db: AsyncSession,
        session_id: UUID,
        ideas: List[IdeaModel],
        top_k: int = 3
    ) -> FusionModel:
        """Takes top_k ranked ideas, fuses them via LLM, and persists in PostgreSQL fusions table."""
        if not ideas:
            raise ValueError("No ideas available for fusion")

        # Pick top_k ideas
        top_ideas = ideas[:top_k]
        source_ids = [str(idea.id) for idea in top_ideas]
        
        # Prepare content for LLM
        inputs = []
        for i, idea in enumerate(top_ideas):
            inputs.append({
                "rank": i + 1,
                "agent": idea.agent_type,
                "title": idea.title,
                "content": idea.content,
                "score": idea.confidence
            })

        system_prompt = (
            "You are a master System Architect and Product Synthesizer. Your job is to read several highly-rated "
            "expert ideas and combine their best elements into a single cohesive, unified, production-grade proposal. "
            "Reconcile conflicts, outline architectural synergy, and identify residual weaknesses."
        )
        user_prompt = f"Merge the following top-rated proposals:\n{inputs}"

        try:
            config = LLMConfig(model=settings.LLM_DEFAULT_MODEL, temperature=0.3)
            provider = LLMFactory.create(settings.LLM_DEFAULT_PROVIDER, config)
            
            res: FusionResultSchema = await provider.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_model=FusionResultSchema
            )
            
            fusion_db = FusionModel(
                session_id=session_id,
                title=res.title,
                description=res.description,
                source_idea_ids=source_ids,
                how_combined=res.how_combined,
                strengths=res.strengths,
                weaknesses=res.weaknesses,
                confidence=res.confidence
            )
            
            db.add(fusion_db)
            await db.flush()
            logger.info(f"Successfully created fused solution for session {session_id}")
            return fusion_db

        except Exception as e:
            logger.error(f"Error in fusion service: {e}")
            # Fallback direct concatenation
            fallback_title = f"Fused Solution: {top_ideas[0].title}"
            fallback_desc = "\n\n---\n\n".join(f"### {i.title} (by {i.agent_type})\n{i.content}" for i in top_ideas)
            
            fusion_db = FusionModel(
                session_id=session_id,
                title=fallback_title,
                description=fallback_desc,
                source_idea_ids=source_ids,
                how_combined="Direct concatenation due to processing fallback.",
                strengths=["Includes all top features"],
                weaknesses=["Needs manual consolidation"],
                confidence=0.5
            )
            db.add(fusion_db)
            await db.flush()
            return fusion_db

# Singleton service instance
fusion_service = FusionService()
