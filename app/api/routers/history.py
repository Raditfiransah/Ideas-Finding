from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.db.session import get_db
from app.db.models.session import DiscussionModel, FusionModel
from typing import List, Dict, Any, Optional
from uuid import UUID
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/history", tags=["History Timeline"])

class TimelineEvent(BaseModel):
    id: UUID
    event_type: str  # "discussion" or "fusion"
    round_number: int
    actor: str       # agent_id or "fusion_engine"
    content: str
    target_idea_id: Optional[UUID] = None
    created_at: datetime

@router.get("/timeline/{session_id}", response_model=List[TimelineEvent])
async def get_session_timeline(session_id: UUID, db: AsyncSession = Depends(get_db)):
    """Retrieve chronological discussion critiques and solution fusions round-by-round."""
    timeline = []
    
    # 1. Fetch round discussions
    stmt_discussions = select(DiscussionModel).where(DiscussionModel.session_id == session_id)
    res_disc = await db.execute(stmt_discussions)
    discussions = res_disc.scalars().all()
    for d in discussions:
        timeline.append(TimelineEvent(
            id=d.id,
            event_type="discussion",
            round_number=d.round_number,
            actor=d.agent_id,
            content=d.content,
            target_idea_id=d.target_idea_id,
            created_at=d.created_at
        ))

    # 2. Fetch fusions
    stmt_fusions = select(FusionModel).where(FusionModel.session_id == session_id)
    res_fus = await db.execute(stmt_fusions)
    fusions = res_fus.scalars().all()
    for idx, f in enumerate(fusions):
        timeline.append(TimelineEvent(
            id=f.id,
            event_type="fusion",
            round_number=idx + 1,  # Fusions occur after idea/critique rounds
            actor="fusion_service",
            content=f"Fusi Ide: {f.title}\nRevisi: {f.how_combined}",
            created_at=f.created_at
        ))

    # Sort timeline by time
    timeline.sort(key=lambda x: (x.round_number, x.created_at))
    return timeline
