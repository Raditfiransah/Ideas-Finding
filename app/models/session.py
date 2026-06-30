from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID, uuid4
from enum import Enum

class SessionStatus(str, Enum):
    PENDING = "pending"
    UNDERSTANDING = "understanding"
    DECOMPOSING = "decomposing"
    GENERATING = "generating"
    NORMALIZING = "normalizing"
    DEDUPLICATING = "deduplicating"
    CLUSTERING = "clustering"
    RANKING = "ranking"
    REVIEWING = "reviewing"
    REFLECTING = "reflecting"
    FUSING = "fusing"
    CONSENSUS = "consensus"
    JUDGING = "judging"
    COMPLETED = "completed"
    FAILED = "failed"

class SessionCreate(BaseModel):
    user_prompt: str = Field(..., min_length=1, max_length=10000)
    config_overrides: Optional[Dict[str, Any]] = None

class ProblemUnderstanding(BaseModel):
    problem: str
    goal: str
    constraints: List[str] = []
    unknown_information: List[str] = []
    success_criteria: List[str] = []

class TaskDecomposition(BaseModel):
    subproblems: List[Dict[str, Any]] = []

class Session(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    status: SessionStatus = SessionStatus.PENDING
    user_prompt: str
    problem_understanding: Optional[ProblemUnderstanding] = None
    task_decomposition: Optional[TaskDecomposition] = None
    iteration_count: int = 0
    max_iterations: int = Field(default=3, ge=1, le=10)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    agent_ids: List[str] = []
