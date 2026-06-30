from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models.session import IdeaModel
from app.services.llm import LLMFactory
from app.services.llm.base import LLMConfig
from app.core.config import settings
from pydantic import BaseModel, Field
from typing import List, Dict, Any
from uuid import UUID
from loguru import logger

class IdeaScoreSchema(BaseModel):
    idea_id: str = Field(description="The UUID of the idea being scored")
    novelty: float = Field(description="Score from 0.0 (generic) to 1.0 (extremely novel)", ge=0.0, le=1.0)
    feasibility: float = Field(description="Score from 0.0 (impossible) to 1.0 (highly feasible)", ge=0.0, le=1.0)
    scalability: float = Field(description="Score from 0.0 (does not scale) to 1.0 (infinitely scalable)", ge=0.0, le=1.0)
    evidence: float = Field(description="Score from 0.0 (no evidence) to 1.0 (backed by solid research)", ge=0.0, le=1.0)
    risk_penalty: float = Field(description="Score from 0.0 (high risk) to 1.0 (no risk / safe)", ge=0.0, le=1.0)
    cost_penalty: float = Field(description="Score from 0.0 (expensive) to 1.0 (low cost / free)", ge=0.0, le=1.0)

class RankingResultSchema(BaseModel):
    scores: List[IdeaScoreSchema]

class RankingService:
    """Evaluates ideas against 8 standard criteria metrics and ranks them using a weighted formula."""

    def __init__(self):
        # Configurable weights for 8 metrics (must sum to positive rating)
        self.weights = {
            "confidence": 0.15,
            "support": 0.15,
            "evidence": 0.10,
            "novelty": 0.15,
            "feasibility": 0.15,
            "scalability": 0.10,
            "risk_penalty": 0.10, # Represented as positive score where higher = safer (less penalty)
            "cost_penalty": 0.10  # Represented as positive score where higher = cheaper (less penalty)
        }

    async def rank_ideas(
        self,
        db: AsyncSession,
        session_id: UUID,
        ideas: List[IdeaModel]
    ) -> List[IdeaModel]:
        """Calculates a multi-metric weighted score for each idea, updates PostgreSQL, and returns them sorted."""
        if not ideas:
            return []

        # 1. Ask LLM to evaluate metrics for all ideas
        ideas_data = [{"id": str(i.id), "title": i.title, "content": i.content} for i in ideas]
        system_prompt = (
            "You are a Senior Project Evaluator. Evaluate each of the following ideas objectively. "
            "Score each idea from 0.0 to 1.0 on: novelty, feasibility, scalability, evidence, risk_penalty (where 1.0 is lowest risk), "
            "and cost_penalty (where 1.0 is lowest cost)."
        )
        user_prompt = f"Evaluate these ideas:\n{ideas_data}"

        try:
            config = LLMConfig(model=settings.LLM_DEFAULT_MODEL, temperature=0.1)
            provider = LLMFactory.create(settings.LLM_DEFAULT_PROVIDER, config)
            
            res: RankingResultSchema = await provider.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_model=RankingResultSchema
            )
            
            score_map = {item.idea_id: item for item in res.scores}
            
            for idea in ideas:
                idea_id_str = str(idea.id)
                metrics = score_map.get(idea_id_str)
                
                # Default metrics if missing
                novelty = metrics.novelty if metrics else 0.5
                feasibility = metrics.feasibility if metrics else 0.5
                scalability = metrics.scalability if metrics else 0.5
                evidence_val = metrics.evidence if metrics else 0.5
                risk_val = metrics.risk_penalty if metrics else 0.5
                cost_val = metrics.cost_penalty if metrics else 0.5
                
                # Support: approximated by original confidence score
                support_val = idea.confidence
                
                # Weighted score calculation
                weighted_score = (
                    (idea.confidence * self.weights["confidence"]) +
                    (support_val * self.weights["support"]) +
                    (evidence_val * self.weights["evidence"]) +
                    (novelty * self.weights["novelty"]) +
                    (feasibility * self.weights["feasibility"]) +
                    (scalability * self.weights["scalability"]) +
                    (risk_val * self.weights["risk_penalty"]) +
                    (cost_val * self.weights["cost_penalty"])
                )
                
                # Update database representation
                idea.confidence = weighted_score
                idea.raw_output = {
                    **(idea.raw_output or {}),
                    "ranking_metrics": {
                        "novelty": novelty,
                        "feasibility": feasibility,
                        "scalability": scalability,
                        "evidence": evidence_val,
                        "risk_safety": risk_val,
                        "cost_efficiency": cost_val,
                        "final_weighted_score": weighted_score
                    }
                }
                db.add(idea)
                
            await db.flush()
            
            # Sort ideas in descending order of score
            ideas.sort(key=lambda x: x.confidence, reverse=True)
            logger.info(f"Successfully ranked {len(ideas)} ideas for session {session_id}")
            return ideas

        except Exception as e:
            logger.error(f"Error ranking ideas: {e}")
            # Fallback sorting by confidence descending
            ideas.sort(key=lambda x: x.confidence, reverse=True)
            return ideas

# Singleton service instance
ranking_service = RankingService()
