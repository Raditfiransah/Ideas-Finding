from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class ImplementationPhase(BaseModel):
    """A phase in the implementation plan for the chosen solution."""

    name: str = Field(
        ..., min_length=1, max_length=200, description="Phase name (e.g., 'Design', 'Testing')"
    )
    description: str = Field(
        ..., min_length=1, max_length=5000, description="Detailed description of the phase"
    )
    order: int = Field(
        ..., ge=1, description="Execution order (1-based)"
    )
    duration_days: Optional[int] = Field(
        default=None, ge=1, description="Estimated duration in days"
    )
    dependencies: list[str] = Field(
        default_factory=list, description="Phase names that must precede this phase"
    )


class FinalRisk(BaseModel):
    """A risk identified in the final deliberation."""

    description: str = Field(
        ..., min_length=1, max_length=2000, description="Description of the risk"
    )
    severity: float = Field(
        ..., ge=0.0, le=1.0, description="Severity score between 0 and 1"
    )
    mitigation: Optional[str] = Field(
        default=None, max_length=2000, description="Suggested mitigation strategy"
    )


class AlternativeSolution(BaseModel):
    """An alternative solution considered during deliberation."""

    description: str = Field(
        ..., min_length=1, max_length=5000, description="Description of the alternative"
    )
    pros: list[str] = Field(
        default_factory=list, description="Advantages of this alternative"
    )
    cons: list[str] = Field(
        default_factory=list, description="Disadvantages of this alternative"
    )
    dismissal_reason: Optional[str] = Field(
        default=None, max_length=2000, description="Reason this alternative was not selected"
    )


class DeliberationMetadata(BaseModel):
    """Metadata about the deliberation process that produced the final output."""

    total_agents: int = Field(
        ..., ge=1, description="Number of agents that participated"
    )
    total_ideas_generated: int = Field(
        ..., ge=0, description="Total ideas generated during the session"
    )
    total_iterations: int = Field(
        ..., ge=1, description="Number of deliberation iterations"
    )
    consensus_method: str = Field(
        ..., min_length=1, max_length=100, description="Method used to reach consensus"
    )
    average_confidence: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Average confidence across all judgments"
    )
    duration_seconds: Optional[float] = Field(
        default=None, ge=0.0, description="Total deliberation duration in seconds"
    )


class FinalOutputResponse(BaseModel):
    """Response schema representing the final consolidated output of a session."""

    id: UUID = Field(default_factory=uuid4, description="Unique output identifier")
    session_id: UUID = Field(..., description="Session this output belongs to")
    title: str = Field(
        ..., min_length=1, max_length=500, description="Title of the final solution"
    )
    summary: str = Field(
        ..., min_length=1, max_length=10000, description="Executive summary of the solution"
    )
    solution: str = Field(
        ..., min_length=1, max_length=50000, description="Detailed solution description"
    )
    implementation_phases: list[ImplementationPhase] = Field(
        default_factory=list, description="Phased implementation plan"
    )
    risks: list[FinalRisk] = Field(
        default_factory=list, description="Identified risks and mitigations"
    )
    alternatives: list[AlternativeSolution] = Field(
        default_factory=list, description="Alternative solutions considered"
    )
    metadata: DeliberationMetadata = Field(
        ..., description="Deliberation process metadata"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Timestamp when the output was generated"
    )
