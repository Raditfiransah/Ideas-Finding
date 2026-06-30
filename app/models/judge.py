from pydantic import BaseModel, Field
from typing import Optional, List, Literal
from datetime import datetime
from uuid import UUID, uuid4

class Candidate(BaseModel):
    candidate_id: str
    title: str
    strengths: List[str] = []
    weaknesses: List[str] = []
    tradeoffs: List[str] = []
    confidence: float = 0.0
    supporting_evidence_count: int = 0
    fusion_id: Optional[UUID] = None

class Judgment(BaseModel):
    selected_solution: str
    decision_type: Literal["best_solution", "hybrid_solution"]
    reason: str
    strengths: List[str] = []
    weaknesses: List[str] = []
    confidence: float = 0.0
    alternative_solutions_considered: List[str] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
