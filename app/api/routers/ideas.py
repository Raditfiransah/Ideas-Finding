from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.db.session import get_db
from app.db.models.session import IdeaModel
from app.services.pool.service import pool_service
from app.services.memory.vector_memory import vector_memory
from app.services.llm import LLMFactory
from app.services.llm.base import LLMConfig
from app.core.config import settings
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel

router = APIRouter(prefix="/ideas", tags=["Ideas Knowledge Pool"])

class IdeaResponse(BaseModel):
    id: UUID
    session_id: UUID
    agent_type: str
    title: str
    content: str
    confidence: float
    category: Optional[str]
    status: str

    class Config:
        from_attributes = True

@router.get("/{session_id}", response_model=List[IdeaResponse])
async def list_session_ideas(session_id: UUID, db: AsyncSession = Depends(get_db)):
    """Fetch all ideas produced within a deliberation session."""
    ideas = await pool_service.get_session_ideas(db, session_id)
    return ideas

@router.get("/search/{session_id}")
async def search_session_ideas(
    session_id: UUID, 
    query: str = Query(..., min_length=3), 
    limit: int = Query(5, ge=1, le=20)
):
    """Perform semantic search using Qdrant vectors to find similar ideas in a session."""
    try:
        config = LLMConfig(model=settings.LLM_DEFAULT_MODEL, temperature=0.0)
        provider = LLMFactory.create(settings.LLM_DEFAULT_PROVIDER, config)
        
        # Create vector representation for query
        query_vector = await provider.get_embedding(query)
        
        # Search in Qdrant
        results = await vector_memory.search_similar_ideas(
            embedding=query_vector,
            limit=limit,
            threshold=0.50
        )
        # Filter matching session_id
        session_results = [r for r in results if r["payload"].get("session_id") == str(session_id)]
        return session_results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Semantic search failed: {e}")
