from langgraph.graph import StateGraph, END
from typing import TypedDict, Optional, List, Dict, Any
from uuid import UUID, uuid4
from datetime import datetime
import asyncio
import json
import time

from pydantic import BaseModel, Field
from app.core.config import settings
from app.services.llm import LLMFactory, LLMConfig
from app.models.session import ProblemUnderstanding, TaskDecomposition
from app.models.judge import Judgment, Candidate
from app.models.final_output import FinalOutput, ImplementationPhase, FinalRisk, AlternativeSolution, DeliberationMetadata
from app.models.idea import Idea, Evidence, Risk
from app.api.websocket.handler import ws_manager
from loguru import logger
from sqlalchemy import select

# Database and services integration
from app.db.session import async_session
from app.db.models.session import SessionModel, IdeaModel, ClusterModel, DiscussionModel, FusionModel, FinalOutputModel
from app.services.agent.manager import agent_manager
from app.services.pool.service import pool_service
from app.services.pool.normalizer import IdeaNormalizer
from app.services.cluster.duplicate import duplicate_detector
from app.services.cluster.service import clustering_service
from app.services.ranking.service import ranking_service
from app.services.fusion.service import fusion_service
from app.services.judge.service import judge_service
from app.services.discussion.service import discussion_service

# === State Definition ===
class DeliberationState(TypedDict):
    session_id: UUID
    user_prompt: str
    iteration_count: int
    max_iterations: int
    start_time: Optional[float]
    
    # Stage outputs
    problem_understanding: Optional[Dict[str, Any]]
    task_decomposition: Optional[Dict[str, Any]]
    ideas: List[Dict[str, Any]]
    normalized_ideas: List[Dict[str, Any]]
    duplicates: List[Dict[str, Any]]
    clusters: List[Dict[str, Any]]
    rankings: List[Dict[str, Any]]
    cross_reviews: List[Dict[str, Any]]
    reflection_result: Optional[Dict[str, Any]]
    fusions: List[Dict[str, Any]]
    candidates: List[Dict[str, Any]]
    judgment: Optional[Dict[str, Any]]
    final_output: Optional[Dict[str, Any]]
    
    # Control metadata
    current_stage: str
    error: Optional[str]
    status: str

# Helper to get default LLM Provider
def get_llm_provider():
    config = LLMConfig(
        model=settings.LLM_DEFAULT_MODEL,
        temperature=0.7,
        timeout=settings.LLM_TIMEOUT
    )
    return LLMFactory.create(settings.LLM_DEFAULT_PROVIDER, config)

# LLM Pydantic schemas for structured generation
class GeneratedIdea(BaseModel):
    title: str
    summary: str
    reasoning: str
    advantages: List[str]
    disadvantages: List[str]
    risks: List[str]
    assumptions: List[str]
    required_resources: List[str]
    confidence: float
    evidence_titles: List[str]
    category: str

class GeneratedIdeasList(BaseModel):
    ideas: List[GeneratedIdea]

# Reflection schema for structural check
class ReflectionSchema(BaseModel):
    status: str = Field(description="Either 'ready_for_fusion' or 'needs_revision'")
    blind_spots: List[str] = Field(description="Any gaps or assumptions missed by the experts")
    weak_assumptions: List[str] = Field(description="Weak points or logic flaws in the ideas")
    unexplored_areas: List[str] = Field(description="Alternative options that warrant investigation")
    recommendations: List[str] = Field(description="Actions for expert agents to refine their designs")

# === Graph Nodes ===

async def problem_understanding_node(state: DeliberationState) -> Dict[str, Any]:
    logger.info(f"[{state['session_id']}] Running stage: Problem Understanding")
    await ws_manager.broadcast(state["session_id"], {
        "type": "stage.started",
        "stage": "understanding",
        "timestamp": datetime.utcnow().isoformat()
    })
    
    provider = get_llm_provider()
    system_prompt = (
        "You are the Moderator. Your job is to understand the user's problem. "
        "Deconstruct the prompt into clear categories: core problem, target goal, constraints, "
        "unknown information, and success criteria."
    )
    
    try:
        result = await provider.generate(
            system_prompt=system_prompt,
            user_prompt=state["user_prompt"],
            response_model=ProblemUnderstanding
        )
        data = result.model_dump()
    except Exception as e:
        logger.error(f"Error in problem_understanding: {e}")
        data = {
            "problem": f"Gagal menganalisis: {str(e)}",
            "goal": "Tujuan tidak terdefinisi",
            "constraints": [],
            "unknown_information": [],
            "success_criteria": []
        }
        
    await ws_manager.broadcast(state["session_id"], {
        "type": "stage.completed",
        "stage": "understanding",
        "data": data,
        "timestamp": datetime.utcnow().isoformat()
    })
    
    return {
        "problem_understanding": data, 
        "current_stage": "understanding",
        "start_time": time.time()
    }

async def task_decomposition_node(state: DeliberationState) -> Dict[str, Any]:
    logger.info(f"[{state['session_id']}] Running stage: Task Decomposition")
    await ws_manager.broadcast(state["session_id"], {
        "type": "stage.started",
        "stage": "planning",
        "timestamp": datetime.utcnow().isoformat()
    })
    
    provider = get_llm_provider()
    system_prompt = (
        "You are the Moderator. Break down the analyzed problem into 3 to 6 distinct subproblems "
        "that independent expert agents can address. Provide a clear title, description, and suggested "
        "agent roles for each subproblem."
    )
    user_prompt = f"Problem Analysis:\n{json.dumps(state['problem_understanding'], indent=2)}"
    
    try:
        result = await provider.generate(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=TaskDecomposition
        )
        data = result.model_dump()
    except Exception as e:
        logger.error(f"Error in task_decomposition: {e}")
        data = {"subproblems": [{"id": "sub_1", "title": "General Implementation", "description": str(e), "suggested_agents": ["Analyst"]}]}
        
    await ws_manager.broadcast(state["session_id"], {
        "type": "stage.completed",
        "stage": "planning",
        "data": data,
        "timestamp": datetime.utcnow().isoformat()
    })
    
    return {"task_decomposition": data, "current_stage": "planning"}

async def idea_generation_node(state: DeliberationState) -> Dict[str, Any]:
    logger.info(f"[{state['session_id']}] Running stage: Idea Generation")
    await ws_manager.broadcast(state["session_id"], {
        "type": "stage.started",
        "stage": "idea_generation",
        "timestamp": datetime.utcnow().isoformat()
    })
    
    # 1. Fetch dynamically configured active/enabled agents from Manager registry
    enabled_agents = agent_manager.get_enabled_agents()
    # Filter to ignore coordination, synthesis, or evaluation roles
    idea_agents = [
        agent for agent in enabled_agents 
        if agent.agent_id not in ["moderator", "reflection", "consensus", "judge"]
    ]
    
    # Fallback to default core agents if none enabled
    if not idea_agents:
        idea_agents = [
            agent_manager.get_agent("analyst"),
            agent_manager.get_agent("engineer"),
            agent_manager.get_agent("researcher"),
            agent_manager.get_agent("critic")
        ]
    
    async def generate_agent_ideas(agent_conf):
        agent_id = agent_conf.agent_id
        role = agent_conf.role
        name = agent_conf.name
        
        await ws_manager.broadcast(state["session_id"], {
            "type": "agent.status_changed",
            "agent_id": agent_id,
            "status": "thinking",
            "progress": 0.3,
            "message": f"{name} sedang merumuskan ide..."
        })
        
        # Instantiate model dynamically based on agent-specific model/provider config
        try:
            config = LLMConfig(
                model=agent_conf.model,
                temperature=agent_conf.temperature,
                timeout=30
            )
            provider = LLMFactory.create(agent_conf.provider, config)
        except Exception as ex:
            logger.warning(f"Failed to load configured model for agent {agent_id}. Falling back to default: {ex}")
            provider = get_llm_provider()

        system_prompt = (
            f"You are a expert AI Agent representing the role: {name} ({role}).\n"
            f"Your objective: {agent_conf.objective}\n"
            f"Thinking Style: {agent_conf.thinking_style}\n"
            f"Constraints: {agent_conf.constraints}\n"
            f"Based on the problem understanding and task subproblems, generate {agent_conf.max_ideas} distinct ideas. "
            "Each idea must contain a title, summary, detailed reasoning, advantages, disadvantages, risks, "
            "assumptions, resources, confidence (0.0 to 1.0), evidence_titles, and category."
        )
        
        user_prompt = (
            f"Problem Understanding:\n{json.dumps(state['problem_understanding'], indent=2)}\n\n"
            f"Task Decomposition:\n{json.dumps(state['task_decomposition'], indent=2)}"
        )
        
        if state["iteration_count"] > 0 and state.get("reflection_result"):
            # Append feedback if this is a reflection revision loop
            user_prompt += f"\n\n--- REVISION FEEDBACK FROM REFLECTION ---\n{json.dumps(state['reflection_result'], indent=2)}"

        try:
            result = await provider.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_model=GeneratedIdeasList
            )
            ideas = []
            
            async with async_session() as db:
                for item in result.ideas:
                    # Save to database Knowledge Pool & index in Qdrant via PoolService
                    idea_db = await pool_service.add_idea(
                        db=db,
                        session_id=state["session_id"],
                        agent_id=agent_id,
                        agent_type=name,
                        title=item.title,
                        content=item.summary + "\n\n" + item.reasoning,
                        confidence=item.confidence,
                        metadata={
                            "advantages": item.advantages,
                            "disadvantages": item.disadvantages,
                            "risks": item.risks,
                            "assumptions": item.assumptions,
                            "required_resources": item.required_resources,
                            "evidence": item.evidence_titles,
                            "category": item.category
                        }
                    )
                    
                    ideas.append({
                        "id": str(idea_db.id),
                        "session_id": str(state["session_id"]),
                        "agent_type": name,
                        "agent_id": agent_id,
                        "title": item.title,
                        "summary": item.summary,
                        "reasoning": item.reasoning,
                        "advantages": item.advantages,
                        "disadvantages": item.disadvantages,
                        "risks": [{"risk": r, "severity": "medium", "mitigation": "To be defined"} for r in item.risks],
                        "assumptions": item.assumptions,
                        "required_resources": item.required_resources,
                        "confidence": item.confidence,
                        "evidence": [{"title": t, "content": "Referenced study"} for t in item.evidence_titles],
                        "references": item.evidence_titles,
                        "category": item.category,
                        "status": "active",
                        "created_at": datetime.utcnow().isoformat()
                    })
                    
                    # Broadcast idea generated event
                    await ws_manager.broadcast(state["session_id"], {
                        "type": "agent.idea_generated",
                        "agent_id": agent_id,
                        "idea": {
                            "id": str(idea_db.id),
                            "title": item.title,
                            "confidence": item.confidence,
                            "summary": item.summary
                        }
                    })
                
                await db.commit()
                
            await ws_manager.broadcast(state["session_id"], {
                "type": "agent.status_changed",
                "agent_id": agent_id,
                "status": "done",
                "progress": 1.0,
                "message": f"{name} selesai menghasilkan {len(ideas)} ide."
            })
            return ideas
        except Exception as e:
            logger.error(f"Error in idea generation for {name}: {e}")
            await ws_manager.broadcast(state["session_id"], {
                "type": "agent.status_changed",
                "agent_id": agent_id,
                "status": "error",
                "progress": 1.0,
                "message": f"Error: {str(e)}"
            })
            return []

    # Run in parallel
    tasks = [generate_agent_ideas(a) for a in idea_agents]
    results = await asyncio.gather(*tasks)
    
    all_ideas = []
    for sublist in results:
        all_ideas.extend(sublist)
        
    await ws_manager.broadcast(state["session_id"], {
        "type": "stage.completed",
        "stage": "idea_generation",
        "data": {"total_ideas": len(all_ideas)},
        "timestamp": datetime.utcnow().isoformat()
    })
    
    return {"ideas": all_ideas, "current_stage": "generating"}

async def normalization_node(state: DeliberationState) -> Dict[str, Any]:
    logger.info(f"[{state['session_id']}] Running stage: Normalization")
    normalized = []
    
    async with async_session() as db:
        for idea_data in state["ideas"]:
            idea_normalized = idea_data.copy()
            # Clean and normalize text using Normalizer service
            idea_normalized["title"] = IdeaNormalizer.normalize_text(idea_normalized["title"])
            idea_normalized["summary"] = IdeaNormalizer.normalize_text(idea_normalized["summary"])
            idea_normalized["reasoning"] = IdeaNormalizer.normalize_text(idea_normalized["reasoning"])
            
            # Extract keywords and append to payload
            keywords = IdeaNormalizer.extract_keywords(idea_normalized["reasoning"])
            idea_normalized["keywords"] = keywords
            idea_normalized["normalized"] = True
            
            # Update PostgreSQL database normalized status
            stmt = select(IdeaModel).where(IdeaModel.id == UUID(idea_normalized["id"]))
            res = await db.execute(stmt)
            idea_db = res.scalar_one_or_none()
            if idea_db:
                idea_db.title = idea_normalized["title"]
                idea_db.content = idea_normalized["summary"] + "\n\n" + idea_normalized["reasoning"]
                idea_db.normalized = True
                idea_db.raw_output = {**(idea_db.raw_output or {}), "keywords": keywords}
                db.add(idea_db)
                
            normalized.append(idea_normalized)
        await db.commit()
        
    return {"normalized_ideas": normalized, "current_stage": "normalizing"}

async def duplicate_detection_node(state: DeliberationState) -> Dict[str, Any]:
    logger.info(f"[{state['session_id']}] Running stage: Duplicate Detection")
    
    async with async_session() as db:
        # Load ORM models for ideas in session
        stmt = select(IdeaModel).where(IdeaModel.session_id == state["session_id"])
        res = await db.execute(stmt)
        ideas_orm = list(res.scalars().all())
        
        # Detect duplicates using hybrid duplicate detector
        duplicates_found = await duplicate_detector.detect_duplicates(ideas_orm)
        
        duplicates_data = []
        for idea_a, idea_b, details in duplicates_found:
            duplicates_data.append({
                "idea_a_id": str(idea_a.id),
                "idea_a_title": idea_a.title,
                "idea_b_id": str(idea_b.id),
                "idea_b_title": idea_b.title,
                "reason": details
            })
            
            # Mark duplicate in PostgreSQL
            idea_b.status = "duplicate"
            db.add(idea_b)
            
        await db.commit()
        
    return {"duplicates": duplicates_data, "current_stage": "deduplicating"}

async def clustering_node(state: DeliberationState) -> Dict[str, Any]:
    logger.info(f"[{state['session_id']}] Running stage: Clustering")
    
    async with async_session() as db:
        # Load active ideas
        stmt = select(IdeaModel).where(
            IdeaModel.session_id == state["session_id"],
            IdeaModel.status == "active"
        )
        res = await db.execute(stmt)
        active_ideas = list(res.scalars().all())
        
        # Invoke Clustering Service (LLM Topic Modeling)
        clusters_orm = await clustering_service.cluster_ideas(db, state["session_id"], active_ideas)
        
        clusters_data = []
        for c in clusters_orm:
            clusters_data.append({
                "id": str(c.id),
                "name": c.name,
                "description": c.description,
                "idea_ids": c.idea_ids,
                "average_confidence": c.average_confidence,
                "total_support": c.total_support
            })
            
        await db.commit()
        
    return {"clusters": clusters_data, "current_stage": "clustering"}

async def ranking_node(state: DeliberationState) -> Dict[str, Any]:
    logger.info(f"[{state['session_id']}] Running stage: Ranking")
    
    async with async_session() as db:
        stmt = select(IdeaModel).where(
            IdeaModel.session_id == state["session_id"],
            IdeaModel.status == "active"
        )
        res = await db.execute(stmt)
        active_ideas = list(res.scalars().all())
        
        # Rank ideas using 8 weighted metrics via RankingService
        ranked_ideas = await ranking_service.rank_ideas(db, state["session_id"], active_ideas)
        
        rankings = []
        for idx, idea in enumerate(ranked_ideas):
            rankings.append({
                "idea_id": str(idea.id),
                "final_score": round(idea.confidence * 10, 2),
                "rank": idx + 1,
                "metrics": idea.raw_output.get("ranking_metrics", {})
            })
            
        await db.commit()
        
    return {"rankings": rankings, "current_stage": "ranking"}

async def cross_review_node(state: DeliberationState) -> Dict[str, Any]:
    logger.info(f"[{state['session_id']}] Running stage: Cross Review")
    
    # 1. Fetch enabled review agents (Critic, Skeptic, Security, Ethics, dsb.)
    enabled_agents = agent_manager.get_enabled_agents()
    review_agents = [
        agent for agent in enabled_agents 
        if agent.agent_id in ["critic", "security", "ethics", "skeptic"]
    ]
    if not review_agents:
        review_agents = [agent_manager.get_agent("critic")]

    # Get active ideas
    top_idea_ids = [r["idea_id"] for r in state["rankings"][:3]]
    top_ideas = [i for i in state["ideas"] if i["id"] in top_idea_ids]

    async with async_session() as db:
        reviews = await discussion_service.run_cross_review(
            db=db,
            session_id=state["session_id"],
            round_number=state["iteration_count"],
            review_agents=review_agents,
            top_ideas=top_ideas
        )
        await db.commit()

    return {"cross_reviews": reviews, "current_stage": "reviewing"}

async def reflection_node(state: DeliberationState) -> Dict[str, Any]:
    logger.info(f"[{state['session_id']}] Running stage: Reflection")
    
    reflection_agent = agent_manager.get_agent("reflection") or agent_manager.get_agent("critic")
    try:
        config = LLMConfig(model=reflection_agent.model, temperature=reflection_agent.temperature)
        provider = LLMFactory.create(reflection_agent.provider, config)
    except Exception:
        provider = get_llm_provider()

    system_prompt = (
        "You are the AI Reflection Analyst. Assess the current debate transcript, rankings, and criticisms. "
        "Identify blind spots, weak assumptions, and evaluate if the panel needs a revision loop to address them. "
        "If critical issues remain, output status as 'needs_revision'. If ideas are robust, output 'ready_for_fusion'."
    )
    
    # Pack discussion context
    context = {
        "ideas": [{"id": i["id"], "title": i["title"], "confidence": i["confidence"]} for i in state["normalized_ideas"]],
        "rankings": state["rankings"],
        "reviews": state["cross_reviews"]
    }
    user_prompt = f"Analyze deliberation state for gaps:\n{json.dumps(context, indent=2)}"

    try:
        res: ReflectionSchema = await provider.generate(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=ReflectionSchema
        )
        data = res.model_dump()
        
        # Max iteration logic check
        if data["status"] == "needs_revision" and state["iteration_count"] >= state["max_iterations"]:
            logger.info("Max iterations reached. Overriding reflection status to ready_for_fusion.")
            data["status"] = "ready_for_fusion"
            
    except Exception as e:
        logger.error(f"Reflection failed: {e}")
        data = {
            "status": "ready_for_fusion",
            "blind_spots": [],
            "weak_assumptions": [],
            "unexplored_areas": [],
            "recommendations": []
        }

    # Increment iteration count if loop triggered
    next_iteration = state["iteration_count"]
    if data["status"] == "needs_revision":
        next_iteration += 1

    return {
        "reflection_result": data, 
        "iteration_count": next_iteration, 
        "current_stage": "reflecting"
    }

async def fusion_node(state: DeliberationState) -> Dict[str, Any]:
    logger.info(f"[{state['session_id']}] Running stage: Fusion")
    
    async with async_session() as db:
        # Load ORM ideas
        stmt = select(IdeaModel).where(
            IdeaModel.session_id == state["session_id"],
            IdeaModel.status == "active"
        )
        res = await db.execute(stmt)
        ideas_orm = list(res.scalars().all())
        
        # Invoke FusionService to merge top-scoring ideas via LLM
        fusion_db = await fusion_service.fuse_ideas(db, state["session_id"], ideas_orm, top_k=3)
        
        fusions_data = [{
            "id": str(fusion_db.id),
            "session_id": str(state["session_id"]),
            "title": fusion_db.title,
            "description": fusion_db.description,
            "source_idea_ids": fusion_db.source_idea_ids,
            "how_combined": fusion_db.how_combined,
            "strengths": fusion_db.strengths,
            "weaknesses": fusion_db.weaknesses,
            "confidence": fusion_db.confidence
        }]
        
        await db.commit()
        
    return {"fusions": fusions_data, "current_stage": "fusing"}

async def consensus_node(state: DeliberationState) -> Dict[str, Any]:
    logger.info(f"[{state['session_id']}] Running stage: Consensus Building")
    
    candidates = []
    for idx, fusion in enumerate(state["fusions"]):
        candidates.append({
            "candidate_id": f"C00{idx+1}",
            "title": fusion["title"],
            "strengths": fusion["strengths"],
            "weaknesses": fusion["weaknesses"],
            "tradeoffs": ["Complexity vs Completeness"],
            "confidence": fusion["confidence"],
            "supporting_evidence_count": len(fusion["source_idea_ids"]),
            "fusion_id": fusion["id"]
        })
        
    return {"candidates": candidates, "current_stage": "consensus"}

async def judge_node(state: DeliberationState) -> Dict[str, Any]:
    logger.info(f"[{state['session_id']}] Running stage: Judge")
    await ws_manager.broadcast(state["session_id"], {
        "type": "stage.started",
        "stage": "judging",
        "timestamp": datetime.utcnow().isoformat()
    })
    
    async with async_session() as db:
        # Load session fusions
        stmt = select(FusionModel).where(FusionModel.session_id == state["session_id"])
        res = await db.execute(stmt)
        fusions_orm = list(res.scalars().all())
        
        # Invoke JudgeService to choose the best fused candidate and compile executive rationale
        final_db = await judge_service.evaluate_and_judge(
            db=db,
            session_id=state["session_id"],
            problem_understanding=state["problem_understanding"],
            fusions=fusions_orm
        )
        
        # Construct state judgment representation
        judgment_data = {
            "selected_solution": final_db.selected_solution.get("title", ""),
            "decision_type": "best_solution",
            "reason": final_db.reason,
            "strengths": final_db.selected_solution.get("key_features", []),
            "weaknesses": final_db.tradeoffs,
            "confidence": final_db.confidence,
            "alternative_solutions_considered": final_db.alternative_solutions,
            "db_id": str(final_db.id)
        }
        
        await db.commit()
        
    await ws_manager.broadcast(state["session_id"], {
        "type": "stage.completed",
        "stage": "judging",
        "data": judgment_data,
        "timestamp": datetime.utcnow().isoformat()
    })
    
    return {"judgment": judgment_data, "current_stage": "judging"}

async def final_output_node(state: DeliberationState) -> Dict[str, Any]:
    logger.info(f"[{state['session_id']}] Running stage: Final Output")
    
    async with async_session() as db:
        # Retrieve final judged output
        stmt = select(FinalOutputModel).where(FinalOutputModel.session_id == state["session_id"])
        res = await db.execute(stmt)
        final_db = res.scalar_one_or_none()
        
        if not final_db:
            # Re-fetch or generate fallback if not created
            raise ValueError("Final output could not be loaded from database.")
        
        # Calculate real-time duration elapsed
        duration_ms = 0
        if state.get("start_time"):
            duration_ms = int((time.time() - state["start_time"]) * 1000)

        # Update metadata information
        metadata = {
            "total_agents_involved": len(agent_manager.get_enabled_agents()) - 3, # minus judge/reflection/consensus
            "total_ideas_generated": len(state["ideas"]),
            "total_iterations": state["iteration_count"] + 1,
            "duration_ms": duration_ms,
            "session_id": str(state["session_id"])
        }
        
        final_db.deliberation_metadata = metadata
        db.add(final_db)
        await db.commit()
        
        # Prepare API dictionary
        data = {
            "executive_summary": final_db.executive_summary,
            "selected_solution": final_db.selected_solution,
            "reason": final_db.reason,
            "tradeoffs": final_db.tradeoffs,
            "implementation_plan": final_db.implementation_plan,
            "potential_risks": final_db.potential_risks,
            "confidence": final_db.confidence,
            "alternative_solutions": final_db.alternative_solutions,
            "deliberation_metadata": metadata
        }
        
    await ws_manager.broadcast(state["session_id"], {
        "type": "session.completed",
        "session_id": str(state["session_id"]),
        "data": data,
        "timestamp": datetime.utcnow().isoformat()
    })
    
    return {"final_output": data, "current_stage": "completed", "status": "completed"}

# === Build Graph ===

# Reflection conditional edge routing function
def reflection_router(state: DeliberationState):
    """Router deciding whether to rerun expert discussions or proceed to fusion."""
    result = state.get("reflection_result")
    if result and result.get("status") == "needs_revision":
        logger.info(f"Reflection loop active: reverting to Cross Review stage (iteration {state['iteration_count']})")
        return "node_cross_review"
    logger.info("Reflection loop complete: proceeding to Fusion stage")
    return "node_fusion"

def build_deliberation_graph() -> StateGraph:
    workflow = StateGraph(DeliberationState)
    
    # Add nodes
    workflow.add_node("node_problem_understanding", problem_understanding_node)
    workflow.add_node("node_task_decomposition", task_decomposition_node)
    workflow.add_node("node_idea_generation", idea_generation_node)
    workflow.add_node("node_normalization", normalization_node)
    workflow.add_node("node_duplicate_detection", duplicate_detection_node)
    workflow.add_node("node_clustering", clustering_node)
    workflow.add_node("node_ranking", ranking_node)
    workflow.add_node("node_cross_review", cross_review_node)
    workflow.add_node("node_reflection", reflection_node)
    workflow.add_node("node_fusion", fusion_node)
    workflow.add_node("node_consensus", consensus_node)
    workflow.add_node("node_judge", judge_node)
    workflow.add_node("node_final_output", final_output_node)
    
    # Define pipeline edges
    workflow.add_edge("node_problem_understanding", "node_task_decomposition")
    workflow.add_edge("node_task_decomposition", "node_idea_generation")
    workflow.add_edge("node_idea_generation", "node_normalization")
    workflow.add_edge("node_normalization", "node_duplicate_detection")
    workflow.add_edge("node_duplicate_detection", "node_clustering")
    workflow.add_edge("node_clustering", "node_ranking")
    workflow.add_edge("node_ranking", "node_cross_review")
    workflow.add_edge("node_cross_review", "node_reflection")
    
    # Add conditional reflection loop edge
    workflow.add_conditional_edges(
        "node_reflection",
        reflection_router,
        {
            "node_cross_review": "node_cross_review",
            "node_fusion": "node_fusion"
        }
    )
    
    workflow.add_edge("node_fusion", "node_consensus")
    workflow.add_edge("node_consensus", "node_judge")
    workflow.add_edge("node_judge", "node_final_output")
    workflow.add_edge("node_final_output", END)
    
    # Set entry point
    workflow.set_entry_point("node_problem_understanding")
    
    return workflow.compile()
