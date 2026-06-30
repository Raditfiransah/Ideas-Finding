import asyncio
from uuid import UUID, uuid4
from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models.session import DiscussionModel
from app.services.llm import LLMFactory, LLMConfig
from app.core.config import settings
from loguru import logger

class IdeaCritiqueSchema(BaseModel):
    weaknesses: List[str] = Field(description="Constructive criticisms or weaknesses in the proposal")
    fusion_opportunities: List[str] = Field(description="Synergy opportunities with other designs")
    suggested_improvements: List[str] = Field(description="Actionable steps to resolve issues")

class DiscussionService:
    """Manages multi-agent structured debates, critiques, and discussion logs."""

    async def critique_idea(
        self,
        db: AsyncSession,
        session_id: UUID,
        round_number: int,
        agent_conf: Any,
        idea_data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Invokes a specific critic expert agent to critique a target proposal and logs to database."""
        try:
            # Create LLM config for reviewer
            config = LLMConfig(
                model=agent_conf.model,
                temperature=agent_conf.temperature,
                timeout=settings.LLM_TIMEOUT
            )
            provider = LLMFactory.create(agent_conf.provider, config)
        except Exception as e:
            logger.warning(f"Failed to create agent LLM provider for {agent_conf.agent_id}, using default: {e}")
            default_config = LLMConfig(model=settings.LLM_DEFAULT_MODEL, temperature=0.7)
            provider = LLMFactory.create(settings.LLM_DEFAULT_PROVIDER, default_config)

        system_prompt = (
            f"You are the {agent_conf.name} ({agent_conf.role}). Analyze the proposed idea critically. "
            "Identify flaws, scalability blocks, integration gaps, security/ethical considerations, "
            "and suggest concrete improvements."
        )
        user_prompt = (
            f"Evaluate this idea:\n"
            f"Title: {idea_data.get('title')}\n"
            f"Summary: {idea_data.get('summary')}\n"
            f"Reasoning: {idea_data.get('reasoning')}"
        )

        try:
            res: IdeaCritiqueSchema = await provider.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_model=IdeaCritiqueSchema
            )
            
            # Store critique in PostgreSQL discussions table
            discussion_db = DiscussionModel(
                session_id=session_id,
                round_number=round_number,
                agent_id=agent_conf.agent_id,
                target_idea_id=UUID(idea_data["id"]),
                content=f"Kritik: {', '.join(res.weaknesses)}\nSaran: {', '.join(res.suggested_improvements)}",
                post_type="critique"
            )
            db.add(discussion_db)
            
            return {
                "id": str(uuid4()),
                "session_id": str(session_id),
                "reviewer": agent_conf.name,
                "reviewer_id": agent_conf.agent_id,
                "target_idea_id": idea_data["id"],
                "weaknesses": res.weaknesses,
                "fusion_opportunities": res.fusion_opportunities,
                "suggested_improvements": res.suggested_improvements,
                "created_at": datetime.utcnow().isoformat()
            }
        except Exception as e:
            logger.error(f"Error executing critique by {agent_conf.agent_id}: {e}")
            return None

    async def run_cross_review(
        self,
        db: AsyncSession,
        session_id: UUID,
        round_number: int,
        review_agents: List[Any],
        top_ideas: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Runs parallel critiques across multiple expert review agents for the top candidate ideas."""
        review_tasks = []
        for idea in top_ideas:
            for agent in review_agents:
                review_tasks.append(
                    self.critique_idea(db, session_id, round_number, agent, idea)
                )
                
        results = await asyncio.gather(*review_tasks)
        return [r for r in results if r is not None]

# Singleton service instance
discussion_service = DiscussionService()
