from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class ClusterCreate(BaseModel):
    """Payload required to create a new cluster of ideas."""

    session_id: UUID = Field(..., description="Session these clusters belong to")
    idea_ids: list[UUID] = Field(
        ..., min_length=1, description="IDs of ideas to include in this cluster"
    )
    label: Optional[str] = Field(
        default=None, max_length=500, description="Optional human-readable label for the cluster"
    )


class ClusterResponse(BaseModel):
    """Response schema representing a cluster of related ideas."""

    id: UUID = Field(default_factory=uuid4, description="Unique cluster identifier")
    session_id: UUID = Field(..., description="Session this cluster belongs to")
    idea_ids: list[UUID] = Field(
        ..., description="IDs of ideas grouped in this cluster"
    )
    label: Optional[str] = Field(
        default=None, max_length=500, description="Human-readable label for the cluster"
    )
    theme: Optional[str] = Field(
        default=None, max_length=2000, description="Identified common theme or topic"
    )
    coherence_score: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Internal coherence score between 0 and 1"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Timestamp when the cluster was created"
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow, description="Timestamp of the last update"
    )
