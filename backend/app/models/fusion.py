from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class FusionCreate(BaseModel):
    """Payload required to fuse multiple ideas into a single consolidated idea."""

    session_id: UUID = Field(..., description="Session this fusion belongs to")
    source_idea_ids: list[UUID] = Field(
        ..., min_length=2, description="IDs of ideas to fuse together (at least 2)"
    )
    rationale: Optional[str] = Field(
        default=None, max_length=5000, description="Reasoning behind fusing these ideas"
    )


class FusionResponse(BaseModel):
    """Response schema representing a fusion operation result."""

    id: UUID = Field(default_factory=uuid4, description="Unique fusion identifier")
    session_id: UUID = Field(..., description="Session this fusion belongs to")
    source_idea_ids: list[UUID] = Field(
        ..., description="IDs of the source ideas that were fused"
    )
    fused_idea_id: Optional[UUID] = Field(
        default=None, description="ID of the resulting fused idea"
    )
    fused_content: Optional[str] = Field(
        default=None, max_length=10000, description="Content of the fused idea"
    )
    rationale: Optional[str] = Field(
        default=None, max_length=5000, description="Reasoning behind the fusion"
    )
    quality_score: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Quality score of the fusion result"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Timestamp when the fusion was created"
    )
