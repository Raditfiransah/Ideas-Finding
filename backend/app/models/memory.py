from __future__ import annotations

import enum
from datetime import datetime
from typing import Any, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class MemoryType(str, enum.Enum):
    """Represents the type or scope of a memory entry."""

    SESSION = "session"
    KNOWLEDGE = "knowledge"
    LONG_TERM = "long_term"
    VECTOR = "vector"


class MemoryEntry(BaseModel):
    """A single memory entry stored for later retrieval."""

    id: UUID = Field(default_factory=uuid4, description="Unique memory identifier")
    session_id: UUID = Field(..., description="Session this memory is associated with")
    type: MemoryType = Field(
        ..., description="Type classification of this memory"
    )
    key: str = Field(
        ..., min_length=1, max_length=500, description="Lookup key for the memory"
    )
    content: str = Field(
        ..., min_length=1, max_length=50000, description="Memory content"
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Arbitrary metadata for filtering and retrieval"
    )
    embedding: Optional[list[float]] = Field(
        default=None, description="Vector embedding for semantic search"
    )
    importance: float = Field(
        default=0.5, ge=0.0, le=1.0, description="Importance score between 0 and 1"
    )
    ttl_seconds: Optional[int] = Field(
        default=None, ge=1, description="Time-to-live in seconds; None means permanent"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when the memory was created",
    )
    expires_at: Optional[datetime] = Field(
        default=None, description="Timestamp when this memory expires"
    )
