from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID

class ImplementationPhase(BaseModel):
    phase: int
    title: str
    tasks: List[str] = []
    estimated_effort: Optional[str] = None

class FinalRisk(BaseModel):
    risk: str
    mitigation: str
    severity: str

class AlternativeSolution(BaseModel):
    title: str
    reason_not_selected: str

class DeliberationMetadata(BaseModel):
    total_agents_involved: int
    total_ideas_generated: int
    total_iterations: int
    duration_ms: int
    session_id: UUID

class FinalOutput(BaseModel):
    executive_summary: str
    problem: str
    selected_solution: Dict[str, Any]
    reason: str
    tradeoffs: List[str] = []
    implementation_plan: List[ImplementationPhase] = []
    potential_risks: List[FinalRisk] = []
    confidence: float = 0.0
    alternative_solutions: List[AlternativeSolution] = []
    deliberation_metadata: DeliberationMetadata
