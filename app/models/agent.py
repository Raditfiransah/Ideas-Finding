from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum

class AgentStatus(str, Enum):
    IDLE = "idle"
    THINKING = "thinking"
    DONE = "done"
    REVIEWING = "reviewing"
    WAITING = "waiting"
    ERROR = "error"

class AgentConfig(BaseModel):
    agent_id: str
    name: str
    enabled: bool = True
    role: str
    system_prompt: str
    objective: str
    thinking_style: str
    constraints: List[str] = []
    output_schema: Optional[Dict[str, Any]] = None
    priority_weight: float = Field(default=1.0, ge=0.0, le=2.0)
    max_ideas: int = Field(default=5, ge=1, le=10)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    model: str = Field(default="gpt-4o")
    provider: str = Field(default="openai")
