from __future__ import annotations

import enum
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class IdeaStatus(str, enum.Enum):
    """Represents the lifecycle status of an idea."""

    ACTIVE = "active"
    MERGED = "merged"
    DEPRECATED = "deprecated"


class Evidence(BaseModel):
    """A piece of evidence supporting or contradicting an idea."""

    content: str = Field(..., min_length=1, description="The evidence text")
    source: Optional[str] = Field(
        default=None, max_length=500, description="Source identifier for the evidence"
    )
    confidence: float = Field(
        default=1.0, ge=0.0, le=1.0, description="Confidence score between 0 and 1"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when the evidence was recorded",
    )


class Risk(BaseModel):
    """A risk associated with an idea, describing potential negative outcomes."""

    description: str = Field(
        ..., min_length=1, max_length=2000, description="Description of the risk"
    )
    severity: float = Field(
        default=0.5, ge=0.0, le=1.0, description="Severity score between 0 and 1"
    )
    likelihood: float = Field(
        default=0.5, ge=0.0, le=1.0, description="Likelihood score between 0 and 1"
    )
    mitigation: Optional[str] = Field(
        default=None, max_length=2000, description="Suggested mitigation strategy"
    )


class IdeaCreate(BaseModel):
    """Payload required to create a new idea."""

    content: str = Field(
        ..., min_length=1, max_length=10000, description="The idea content or description"
    )
    agent_id: str = Field(
        ..., min_length=1, max_length=100, description="ID of the originating agent"
    )
    session_id: UUID = Field(..., description="Session this idea belongs to")
    parent_id: Optional[UUID] = Field(
        default=None, description="ID of the parent idea if this is a refinement"
    )
    evidence: list[Evidence] = Field(
        default_factory=list, description="Supporting evidence for the idea"
    )


class IdeaResponse(BaseModel):
    """Response schema representing a single idea."""

    id: UUID = Field(default_factory=uuid4, description="Unique idea identifier")
    content: str = Field(
        ..., min_length=1, max_length=10000, description="The idea content or description"
    )
    status: IdeaStatus = Field(
        default=IdeaStatus.ACTIVE, description="Current status of the idea"
    )
    agent_id: str = Field(
        ..., min_length=1, max_length=100, description="ID of the originating agent"
    )
    session_id: UUID = Field(..., description="Session this idea belongs to")
    parent_id: Optional[UUID] = Field(
        default=None, description="ID of the parent idea if this is a refinement"
    )
    evidence: list[Evidence] = Field(
        default_factory=list, description="Supporting evidence for the idea"
    )
    risks: list[Risk] = Field(
        default_factory=list, description="Associated risks"
    )
    score: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Normalized quality or ranking score"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Timestamp when the idea was created"
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow, description="Timestamp of the last update"
    )
