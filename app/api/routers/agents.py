from fastapi import APIRouter, HTTPException, Depends
from app.services.agent.manager import agent_manager
from app.models.agent import AgentConfig
from typing import List

router = APIRouter(prefix="/agents", tags=["Agents Registry"])

@router.get("", response_model=List[AgentConfig])
async def list_agents():
    """Retrieve lists of all available expert agents and their configs in the registry."""
    return agent_manager.get_all_agents()

@router.get("/{agent_id}", response_model=AgentConfig)
async def get_agent(agent_id: str):
    """Retrieve details for a single agent."""
    agent = agent_manager.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found.")
    return agent

@router.put("/{agent_id}", response_model=AgentConfig)
async def update_agent(agent_id: str, updates: dict):
    """Update configuration variables (e.g. model, temperature, enabled) for a specific agent."""
    agent = agent_manager.configure_agent(agent_id, updates)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found.")
    return agent
