from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models.session import IdeaModel, ClusterModel
from app.services.llm import LLMFactory
from app.services.llm.base import LLMConfig
from app.core.config import settings
from pydantic import BaseModel, Field
from typing import List, Dict, Any
from uuid import UUID
from loguru import logger

class ThematicClusterSchema(BaseModel):
    name: str = Field(description="Short thematic title of the cluster")
    description: str = Field(description="Summary of what makes these ideas belong together")
    idea_ids: List[str] = Field(description="List of UUID strings of the ideas that belong to this cluster")

class ClusteringResultSchema(BaseModel):
    clusters: List[ThematicClusterSchema]

class ClusteringService:
    """Groups ideas into thematic clusters using LLM-powered semantic topic modeling."""

    async def cluster_ideas(
        self,
        db: AsyncSession,
        session_id: UUID,
        ideas: List[IdeaModel]
    ) -> List[ClusterModel]:
        """Asks the LLM to group a list of ideas into distinct thematic clusters and persists them."""
        if not ideas:
            return []

        # 1. Prepare ideas list for LLM context
        ideas_input = []
        idea_map = {}
        for idea in ideas:
            ideas_input.append({
                "id": str(idea.id),
                "agent": idea.agent_type,
                "title": idea.title,
                "content": idea.content,
                "confidence": idea.confidence
            })
            idea_map[str(idea.id)] = idea

        system_prompt = (
            "You are an expert data scientist and NLP modeling system. Your task is to perform thematic "
            "clustering on a list of proposed ideas. Group similar concepts together. Every idea should be placed "
            "in at least one cluster. Give each cluster a descriptive name, description, and list of matching idea IDs."
        )
        user_prompt = f"Perform topic clustering on the following ideas:\n{ideas_input}"

        try:
            config = LLMConfig(model=settings.LLM_DEFAULT_MODEL, temperature=0.2)
            provider = LLMFactory.create(settings.LLM_DEFAULT_PROVIDER, config)
            
            clustering_res: ClusteringResultSchema = await provider.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_model=ClusteringResultSchema
            )
            
            created_clusters = []
            for cl in clustering_res.clusters:
                # Calculate average confidence and total support
                valid_ids = [i_id for i_id in cl.idea_ids if i_id in idea_map]
                if not valid_ids:
                    continue
                
                total_conf = sum(idea_map[i_id].confidence for i_id in valid_ids)
                avg_conf = total_conf / len(valid_ids)
                
                cluster_db = ClusterModel(
                    session_id=session_id,
                    name=cl.name,
                    description=cl.description,
                    idea_ids=valid_ids,
                    average_confidence=avg_conf,
                    total_support=len(valid_ids)
                )
                
                db.add(cluster_db)
                created_clusters.append(cluster_db)
            
            await db.flush()
            logger.info(f"Successfully created {len(created_clusters)} clusters for session {session_id}")
            return created_clusters

        except Exception as e:
            logger.error(f"Error in LLM clustering service: {e}")
            # Fallback to simple fallback category clustering
            return await self._fallback_clustering(db, session_id, ideas)

    async def _fallback_clustering(
        self,
        db: AsyncSession,
        session_id: UUID,
        ideas: List[IdeaModel]
    ) -> List[ClusterModel]:
        """Simple fallback that groups ideas by agent role if LLM fails."""
        categories = {}
        for idea in ideas:
            cat = idea.category or idea.agent_type or "General"
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(idea)
            
        created_clusters = []
        for cat_name, cat_ideas in categories.items():
            avg_conf = sum(i.confidence for i in cat_ideas) / len(cat_ideas)
            cluster_db = ClusterModel(
                session_id=session_id,
                name=f"Thema: {cat_name.title()}",
                description=f"Kumpulan ide dengan kategori {cat_name}.",
                idea_ids=[str(i.id) for i in cat_ideas],
                average_confidence=avg_conf,
                total_support=len(cat_ideas)
            )
            db.add(cluster_db)
            created_clusters.append(cluster_db)
            
        await db.flush()
        return created_clusters

# Singleton service instance
clustering_service = ClusteringService()
