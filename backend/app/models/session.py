from __future__ import annotations

import enum
from datetime import datetime
from typing import Any, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class SessionStatus(str, enum.Enum):
    """Represents the possible states of a discussion session."""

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
    PAUSED = "paused"


class ProblemUnderstanding(BaseModel):
    """Structured understanding of the user's problem after initial analysis."""

    problem: str = Field(..., min_length=1, description="The core problem statement")
    goal: str = Field(..., min_length=1, description="The desired outcome or goal")
    constraints: list[str] = Field(
        default_factory=list, description="Known constraints and limitations"
    )
    unknown_information: list[str] = Field(
        default_factory=list, description="Information gaps identified"
    )
    success_criteria: list[str] = Field(
        default_factory=list, description="Measurable criteria for success"
    )


class TaskDecomposition(BaseModel):
    """Decomposition of the main problem into smaller subproblems."""

    subproblems: list[dict[str, Any]] = Field(
        default_factory=list,
        description="List of subproblems, each as a dictionary with structured details",
    )


class SessionCreate(BaseModel):
    """Payload required to create a new discussion session."""

    user_prompt: str = Field(
        ..., min_length=1, max_length=10000, description="The user's input prompt"
    )
    config_overrides: Optional[dict[str, Any]] = Field(
        default=None, description="Optional overrides for session configuration"
    )


class SessionResponse(BaseModel):
    """Response schema representing a discussion session."""

    id: UUID = Field(default_factory=uuid4, description="Unique session identifier")
    status: SessionStatus = Field(
        default=SessionStatus.PENDING, description="Current session status"
    )
    user_prompt: str = Field(
        ..., min_length=1, max_length=10000, description="The original user prompt"
    )
    iteration_count: int = Field(
        default=0, ge=0, description="Number of iterations completed"
    )
    max_iterations: int = Field(
        default=3, ge=1, le=100, description="Maximum allowed iterations"
    )
    agent_ids: list[str] = Field(
        default_factory=list, description="IDs of agents participating in this session"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Timestamp when the session was created"
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow, description="Timestamp of the last update"
    )
    completed_at: Optional[datetime] = Field(
        default=None, description="Timestamp when the session completed or failed"
    )
