from __future__ import annotations

import enum
from datetime import datetime
from typing import Any, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class AgentStatus(str, enum.Enum):
    """Represents the possible states of an agent during execution."""

    IDLE = "idle"
    THINKING = "thinking"
    DONE = "done"
    REVIEWING = "reviewing"
    WAITING = "waiting"
    ERROR = "error"


class AgentConfig(BaseModel):
    """Configuration for an agent's behavior and capabilities."""

    name: str = Field(
        ..., min_length=1, max_length=100, description="Human-readable agent name"
    )
    role: str = Field(
        ..., min_length=1, max_length=200, description="Role description for the agent"
    )
    model: str = Field(
        default="gpt-4", min_length=1, max_length=100, description="LLM model identifier"
    )
    temperature: float = Field(
        default=0.7, ge=0.0, le=2.0, description="Sampling temperature for generation"
    )
    max_tokens: int = Field(
        default=2048, ge=1, le=128000, description="Maximum tokens per response"
    )
    system_prompt: Optional[str] = Field(
        default=None, max_length=10000, description="Custom system prompt override"
    )
    tools: list[str] = Field(
        default_factory=list, description="List of tool names available to this agent"
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Arbitrary metadata key-value pairs"
    )


class AgentResponse(BaseModel):
    """Response schema representing an agent and its current state."""

    id: UUID = Field(default_factory=uuid4, description="Unique agent identifier")
    session_id: UUID = Field(..., description="Session this agent belongs to")
    status: AgentStatus = Field(
        default=AgentStatus.IDLE, description="Current agent status"
    )
    config: AgentConfig = Field(..., description="Agent configuration")
    iteration: int = Field(
        default=0, ge=0, description="Current iteration number"
    )
    output: Optional[str] = Field(
        default=None, max_length=50000, description="Latest output from the agent"
    )
    error_message: Optional[str] = Field(
        default=None, max_length=2000, description="Error details if status is error"
    )
    started_at: Optional[datetime] = Field(
        default=None, description="Timestamp when the agent started processing"
    )
    completed_at: Optional[datetime] = Field(
        default=None, description="Timestamp when the agent completed processing"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when the agent record was created",
    )


class AgentCreate(BaseModel):
    """Schema for creating a new custom agent."""
    id: str = Field(
        ..., min_length=1, max_length=50,
        pattern=r'^[a-z][a-z0-9_]*$',
        description="Unique agent identifier (lowercase, no spaces)",
    )
    name: str = Field(..., min_length=1, max_length=100, description="Display name")
    role: str = Field(..., min_length=1, max_length=500, description="Agent role description")
    enabled: bool = True
    provider: str = "openai"
    model: str = "gpt-4o"
    temperature: float = Field(default=0.5, ge=0.0, le=2.0)
    max_tokens: int = Field(default=4096, ge=1, le=128000)
    max_ideas: int = Field(default=5, ge=1, le=20)
    priority_weight: float = Field(default=1.0, ge=0.0, le=10.0)
    thinking_style: str = "custom"


class AgentUpdate(BaseModel):
    """Schema for updating an existing agent (all fields optional)."""
    enabled: Optional[bool] = None
    provider: Optional[str] = None
    model: Optional[str] = None
    temperature: Optional[float] = Field(default=None, ge=0.0, le=2.0)
    max_tokens: Optional[int] = Field(default=None, ge=1, le=128000)
    max_ideas: Optional[int] = Field(default=None, ge=1, le=20)
    priority_weight: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    thinking_style: Optional[str] = None
