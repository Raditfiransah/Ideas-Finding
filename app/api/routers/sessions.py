from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from uuid import UUID
import uuid
from typing import List

from app.db.session import get_db
from app.db.models.session import SessionModel
from app.models.session import SessionCreate
from app.services.orchestrator.runner import DeliberationRunner
from loguru import logger

router = APIRouter(prefix="/sessions", tags=["Sessions"])

@router.post("")
async def create_session(payload: SessionCreate, db: AsyncSession = Depends(get_db)):
    """Create a new deliberation session."""
    session = SessionModel(
        id=uuid.uuid4(),
        user_prompt=payload.user_prompt,
        status="pending",
        config=payload.config_overrides or {}
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return {
        "id": session.id,
        "user_prompt": session.user_prompt,
        "status": session.status,
        "created_at": session.created_at
    }

@router.get("")
async def list_sessions(db: AsyncSession = Depends(get_db)):
    """List all sessions ordered by creation date."""
    result = await db.execute(
        select(SessionModel).order_by(SessionModel.created_at.desc())
    )
    sessions = result.scalars().all()
    return [
        {
            "id": s.id,
            "user_prompt": s.user_prompt,
            "status": s.status,
            "created_at": s.created_at
        }
        for s in sessions
    ]

@router.get("/{session_id}")
async def get_session(session_id: UUID, db: AsyncSession = Depends(get_db)):
    """Retrieve full details of a session including ideas, clusters, and final output."""
    result = await db.execute(
        select(SessionModel)
        .options(
            selectinload(SessionModel.ideas),
            selectinload(SessionModel.clusters),
            selectinload(SessionModel.final_output)
        )
        .filter(SessionModel.id == session_id)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Serialize SQLAlchemy models to dictionaries
    ideas_list = []
    for idea in session.ideas:
        ideas_list.append({
            "id": idea.id,
            "agent_type": idea.agent_type,
            "title": idea.title,
            "summary": idea.summary,
            "reasoning": idea.reasoning,
            "advantages": idea.advantages,
            "disadvantages": idea.disadvantages,
            "risks": idea.risks,
            "assumptions": idea.assumptions,
            "required_resources": idea.required_resources,
            "confidence": idea.confidence,
            "evidence": idea.evidence,
            "references": idea.references,
            "category": idea.category,
            "created_at": idea.created_at
        })

    clusters_list = []
    for cluster in session.clusters:
        clusters_list.append({
            "id": cluster.id,
            "name": cluster.name,
            "description": cluster.description,
            "idea_ids": cluster.idea_ids,
            "average_confidence": cluster.average_confidence,
            "total_support": cluster.total_support
        })

    final_out = None
    if session.final_output:
        fo = session.final_output
        final_out = {
            "executive_summary": fo.executive_summary,
            "selected_solution": fo.selected_solution,
            "reason": fo.reason,
            "tradeoffs": fo.tradeoffs,
            "implementation_plan": fo.implementation_plan,
            "potential_risks": fo.potential_risks,
            "confidence": fo.confidence,
            "alternative_solutions": fo.alternative_solutions,
            "deliberation_metadata": fo.deliberation_metadata
        }

    return {
        "id": session.id,
        "user_prompt": session.user_prompt,
        "status": session.status,
        "problem_understanding": session.problem_understanding,
        "task_decomposition": session.task_decomposition,
        "iteration_count": session.iteration_count,
        "created_at": session.created_at,
        "completed_at": session.completed_at,
        "ideas": ideas_list,
        "clusters": clusters_list,
        "final_output": final_out
    }

async def run_deliberation_background(session_id: UUID, prompt: str, config: dict):
    runner = DeliberationRunner(session_id, config)
    try:
        await runner.run(prompt)
    except Exception as e:
        logger.error(f"Background deliberation task failed: {e}")

@router.post("/{session_id}/start")
async def start_session_deliberation(
    session_id: UUID,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Trigger the deliberation engine for a session in the background."""
    session = await db.get(SessionModel, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
        
    if session.status in ["running", "completed"]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot start deliberation: Session is already {session.status}"
        )

    # Update session status to running in DB
    session.status = "running"
    await db.commit()
    await db.refresh(session)

    # Add background task
    background_tasks.add_task(
        run_deliberation_background,
        session.id,
        session.user_prompt,
        session.config
    )

    return {"message": "Deliberation started in background", "session_id": session_id}
