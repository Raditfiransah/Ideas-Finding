"""
Agent configuration endpoints.

Provides read and update access to the available deliberation agents
via the ``AgentRegistry`` singleton.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from loguru import logger

from app.core.deps import require_admin
from app.models.agent import AgentCreate, AgentUpdate
from app.services.agent.registry import agent_registry

# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

router = APIRouter(prefix="/agents", tags=["Agents"])


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("")
async def list_agents(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(50, ge=1, le=100, description="Max records to return"),
) -> list[dict[str, Any]]:
    """List all available agents with their current configuration."""
    all_agents = agent_registry.list_agents()
    page = all_agents[skip : skip + limit]
    logger.debug("Listed {} agents (skip={}, limit={})", len(page), skip, limit)
    return page


@router.get("/custom")
async def list_custom_agents() -> list[dict]:
    """List only the custom (non-default) agents."""
    return agent_registry.list_custom_agents()


@router.get("/{agent_id}")
async def get_agent(agent_id: str) -> dict[str, Any]:
    """Retrieve a single agent by its string identifier."""
    agent = agent_registry.get_agent(agent_id)
    if agent is None:
        raise HTTPException(
            status_code=404,
            detail=f"Agent {agent_id!r} not found",
        )
    logger.debug("Retrieved agent: id={}", agent_id)
    return agent


@router.patch("/{agent_id}")
async def update_agent(
    agent_id: str,
    payload: AgentUpdate,
    user: dict = Depends(require_admin),
) -> dict:
    """Partially update an agent's configuration.

    Requires admin privileges.  Acceptable fields are defined in ``AgentUpdate``.
    Immutable fields (``id``, ``name``, ``role``) are silently ignored.
    """
    # Convert only non-None values
    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    result = agent_registry.update_agent(agent_id, updates)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"Agent {agent_id!r} not found",
        )
    logger.info(
        "Agent updated: id={}, fields={}, by={}",
        agent_id,
        set(updates.keys()),
        user.get("role", "unknown"),
    )
    return result


@router.patch("/{agent_id}/provider")
async def update_agent_provider(
    agent_id: str,
    payload: dict,
    user: dict = Depends(require_admin),
) -> dict:
    """Update an agent's LLM provider and model.

    Requires admin privileges.
    """
    allowed = {"provider", "model", "temperature", "max_tokens"}
    updates = {k: v for k, v in payload.items() if k in allowed}
    result = agent_registry.update_agent(agent_id, updates)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"Agent {agent_id!r} not found",
        )
    logger.info(
        "Agent provider updated: id={}, updates={}, by={}",
        agent_id,
        updates,
        user.get("role", "unknown"),
    )
    return result


@router.post("", status_code=201)
async def create_agent(
    payload: AgentCreate,
    user: dict = Depends(require_admin),
) -> dict:
    """Register a new custom agent.

    Requires admin privileges.  The agent ``id`` must be unique and follow
    the pattern ``^[a-z][a-z0-9_]*$``.

    Returns the created agent configuration.
    """
    try:
        agent = agent_registry.add_agent(payload.model_dump())
        logger.info("Agent created: id={}, by={}", agent["id"], user.get("role", "unknown"))
        return agent
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/{agent_id}", status_code=204)
async def delete_agent(
    agent_id: str,
    user: dict = Depends(require_admin),
):
    """Delete a custom agent.

    Requires admin privileges.  Default (built-in) agents cannot be deleted.
    """
    try:
        removed = agent_registry.remove_agent(agent_id)
        if not removed:
            raise HTTPException(
                status_code=404,
                detail=f"Agent {agent_id!r} not found",
            )
        logger.info("Agent deleted: id={}, by={}", agent_id, user.get("role", "unknown"))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/reset")
async def reset_agents(
    user: dict = Depends(require_admin),
) -> dict:
    """Reset all agents to their built-in defaults.

    Requires admin privileges.  Any custom agents that were added will be lost.
    """
    count = agent_registry.reset_to_defaults()
    logger.info(
        "Agent registry reset: {} agents, by={}",
        count,
        user.get("role", "unknown"),
    )
    return {"status": "ok", "agents_reset": count}


@router.get("/custom")
async def list_custom_agents() -> list[dict]:
    """List only the custom (non-default) agents."""
    return agent_registry.list_custom_agents()
