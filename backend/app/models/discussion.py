from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class DiscussionPostCreate(BaseModel):
    """Payload required to create a new discussion post."""

    session_id: UUID = Field(..., description="Session this post belongs to")
    agent_id: str = Field(
        ..., min_length=1, max_length=100, description="ID of the posting agent"
    )
    content: str = Field(
        ..., min_length=1, max_length=20000, description="Post content"
    )
    parent_post_id: Optional[UUID] = Field(
        default=None, description="ID of the parent post if this is a reply"
    )
    metadata: Optional[dict[str, str]] = Field(
        default=None, description="Optional metadata key-value pairs"
    )


class DiscussionPost(BaseModel):
    """Response schema representing a single discussion post."""

    id: UUID = Field(default_factory=uuid4, description="Unique post identifier")
    session_id: UUID = Field(..., description="Session this post belongs to")
    agent_id: str = Field(
        ..., min_length=1, max_length=100, description="ID of the posting agent"
    )
    content: str = Field(
        ..., min_length=1, max_length=20000, description="Post content"
    )
    parent_post_id: Optional[UUID] = Field(
        default=None, description="ID of the parent post if this is a reply"
    )
    reply_count: int = Field(
        default=0, ge=0, description="Number of replies to this post"
    )
    metadata: dict[str, str] = Field(
        default_factory=dict, description="Metadata key-value pairs"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Timestamp when the post was created"
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow, description="Timestamp of the last update"
    )


class CrossReviewCreate(BaseModel):
    """Payload required to create a cross-review of a discussion post."""

    post_id: UUID = Field(..., description="ID of the post being reviewed")
    reviewer_agent_id: str = Field(
        ..., min_length=1, max_length=100, description="ID of the reviewing agent"
    )
    feedback: str = Field(
        ..., min_length=1, max_length=10000, description="Cross-review feedback"
    )
    suggested_improvements: Optional[list[str]] = Field(
        default=None, description="List of suggested improvements"
    )


class CrossReview(BaseModel):
    """Response schema representing a cross-review."""

    id: UUID = Field(default_factory=uuid4, description="Unique cross-review identifier")
    post_id: UUID = Field(..., description="ID of the post being reviewed")
    reviewer_agent_id: str = Field(
        ..., min_length=1, max_length=100, description="ID of the reviewing agent"
    )
    feedback: str = Field(
        ..., min_length=1, max_length=10000, description="Cross-review feedback"
    )
    suggested_improvements: list[str] = Field(
        default_factory=list, description="List of suggested improvements"
    )
    helpfulness_score: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Helpfulness score between 0 and 1"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when the cross-review was created",
    )
