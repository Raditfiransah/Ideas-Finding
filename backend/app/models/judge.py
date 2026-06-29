from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class Candidate(BaseModel):
    """A candidate idea being evaluated by the judge."""

    idea_id: UUID = Field(..., description="ID of the candidate idea")
    content: str = Field(
        ..., min_length=1, max_length=10000, description="Content of the candidate"
    )
    source_agent_id: str = Field(
        ..., min_length=1, max_length=100, description="ID of the originating agent"
    )
    score: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Current evaluation score"
    )


class Judgment(BaseModel):
    """A judgment evaluating a candidate idea against criteria."""

    candidate_id: UUID = Field(..., description="ID of the candidate being judged")
    judge_agent_id: str = Field(
        ..., min_length=1, max_length=100, description="ID of the judging agent"
    )
    score: float = Field(
        ..., ge=0.0, le=1.0, description="Judgment score between 0 and 1"
    )
    reasoning: str = Field(
        ..., min_length=1, max_length=10000, description="Detailed reasoning for the judgment"
    )
    criteria_scores: dict[str, float] = Field(
        default_factory=dict,
        description="Per-criterion scores (e.g., {'feasibility': 0.8, 'impact': 0.7})",
    )


class JudgmentResponse(BaseModel):
    """Response schema representing the outcome of a judgment process."""

    id: UUID = Field(default_factory=uuid4, description="Unique judgment session identifier")
    session_id: UUID = Field(..., description="Session this judgment belongs to")
    candidates: list[Candidate] = Field(
        ..., description="List of candidates that were evaluated"
    )
    judgments: list[Judgment] = Field(
        ..., description="List of judgments made"
    )
    consensus_score: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Overall consensus score"
    )
    selected_idea_id: Optional[UUID] = Field(
        default=None, description="ID of the winning idea, if any"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when the judgment was created",
    )
