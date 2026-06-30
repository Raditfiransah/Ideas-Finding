from pydantic import BaseModel, Field
from typing import Optional, List, Literal
from datetime import datetime
from uuid import UUID, uuid4

class Evidence(BaseModel):
    title: str
    content: str
    source: Optional[str] = None
    url: Optional[str] = None

class Risk(BaseModel):
    risk: str
    severity: Literal["low", "medium", "high"]
    mitigation: Optional[str] = None

class Idea(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    session_id: UUID
    agent_type: str
    title: str
    summary: str
    reasoning: str
    advantages: List[str] = []
    disadvantages: List[str] = []
    risks: List[Risk] = []
    assumptions: List[str] = []
    required_resources: List[str] = []
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence: List[Evidence] = []
    references: List[str] = []
    category: Optional[str] = None
    status: Literal["active", "merged", "deprecated"] = "active"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    normalized: bool = False
