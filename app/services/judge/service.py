from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models.session import FinalOutputModel, FusionModel
from app.services.llm import LLMFactory
from app.services.llm.base import LLMConfig
from app.core.config import settings
from pydantic import BaseModel, Field
from typing import List, Dict, Any
from uuid import UUID
from loguru import logger

class SolutionDetailsSchema(BaseModel):
    title: str = Field(description="Title of the selected solution")
    architecture: str = Field(description="Summary of the technical design or system flow")
    key_features: List[str] = Field(description="Core functional components")

class RiskMitigationSchema(BaseModel):
    risk: str = Field(description="Identified risk")
    severity: str = Field(description="Severity (High, Medium, Low)")
    mitigation: str = Field(description="Step-by-step mitigation action")

class PhasePlanSchema(BaseModel):
    phase: str = Field(description="Phase name (e.g. Phase 1: MVP)")
    timeline: str = Field(description="Estimated timeline")
    deliverables: List[str] = Field(description="Concrete deliverables")

class JudgeResultSchema(BaseModel):
    executive_summary: str = Field(description="High-level overview of the decision process and solution")
    selected_solution: SolutionDetailsSchema = Field(description="Structured details of the chosen architecture")
    reason: str = Field(description="Reasoning explaining why this candidate best fits constraints & criteria")
    tradeoffs: List[str] = Field(description="Core design tradeoffs or compromises made")
    implementation_plan: List[PhasePlanSchema] = Field(description="Chronological step-by-step phases to execute the design")
    potential_risks: List[RiskMitigationSchema] = Field(description="Detailed risk-to-mitigation mapping")
    confidence: float = Field(description="Overall probability of project success (0.0 to 1.0)", ge=0.0, le=1.0)
    alternative_solutions: List[str] = Field(description="Summaries of rejected alternative concepts and why they failed")

class JudgeService:
    """Acts as the impartial final evaluator to select the best solution and structure the final report."""

    async def evaluate_and_judge(
        self,
        db: AsyncSession,
        session_id: UUID,
        problem_understanding: Dict[str, Any],
        fusions: List[FusionModel]
    ) -> FinalOutputModel:
        """Evaluates fused candidate solutions against constraints and success criteria, producing the final report."""
        if not fusions:
            raise ValueError("No fused solution candidates available for evaluation")

        # 1. Prepare evaluation context
        fusions_data = []
        for f in fusions:
            fusions_data.append({
                "title": f.title,
                "description": f.description,
                "how_combined": f.how_combined,
                "strengths": f.strengths,
                "weaknesses": f.weaknesses,
                "confidence": f.confidence
            })

        system_prompt = (
            "You are the Impartial Consensus Judge. Your role is to evaluate the fused candidate solutions against "
            "the original problem understanding, constraints, and success criteria. Select the single best solution, "
            "justify your choice, detail architectural trade-offs, map out a phased implementation plan, and list "
            "mitigations for potential risks."
        )
        user_prompt = (
            f"Problem Context:\n{problem_understanding}\n\n"
            f"Candidate Fused Solutions:\n{fusions_data}"
        )

        try:
            config = LLMConfig(model=settings.LLM_DEFAULT_MODEL, temperature=0.2)
            provider = LLMFactory.create(settings.LLM_DEFAULT_PROVIDER, config)
            
            res: JudgeResultSchema = await provider.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_model=JudgeResultSchema
            )
            
            # Save final output
            final_db = FinalOutputModel(
                session_id=session_id,
                executive_summary=res.executive_summary,
                selected_solution={
                    "title": res.selected_solution.title,
                    "architecture": res.selected_solution.architecture,
                    "key_features": res.selected_solution.key_features
                },
                reason=res.reason,
                tradeoffs=res.tradeoffs,
                implementation_plan=[
                    {
                        "phase": p.phase,
                        "timeline": p.timeline,
                        "deliverables": p.deliverables
                    }
                    for p in res.implementation_plan
                ],
                potential_risks=[
                    {
                        "risk": r.risk,
                        "severity": r.severity,
                        "mitigation": r.mitigation
                    }
                    for r in res.potential_risks
                ],
                confidence=res.confidence,
                alternative_solutions=res.alternative_solutions,
                deliberation_metadata={}
            )
            
            db.add(final_db)
            await db.flush()
            logger.info(f"Successfully judged and finalized deliberation for session {session_id}")
            return final_db

        except Exception as e:
            logger.error(f"Error in Judge service: {e}")
            # Fallback output
            final_db = FinalOutputModel(
                session_id=session_id,
                executive_summary="Fallback synthesis report generated due to a processing exception.",
                selected_solution={
                    "title": fusions[0].title,
                    "architecture": fusions[0].description[:500],
                    "key_features": ["Consolidated core features"]
                },
                reason="Automatic fallback selection.",
                tradeoffs=["Fallback evaluation"],
                implementation_plan=[{"phase": "Phase 1", "timeline": "TBD", "deliverables": []}],
                potential_risks=[],
                confidence=0.5,
                alternative_solutions=[],
                deliberation_metadata={}
            )
            db.add(final_db)
            await db.flush()
            return final_db

# Singleton service instance
judge_service = JudgeService()
