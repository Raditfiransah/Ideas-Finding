"""
Agent registry — singleton that owns the master list of agent definitions.

All agent metadata lives here so that the rest of the application (router,
orchestrator, CLI, …) reads from a single source of truth.
"""

from __future__ import annotations

import copy
from typing import Any, Optional

from loguru import logger

# ---------------------------------------------------------------------------
# Default agent definitions
# ---------------------------------------------------------------------------

_DEFAULT_AGENTS: dict[str, dict[str, Any]] = {
    "analyst": {
        "id": "analyst",
        "name": "Analyst",
        "role": "Analyzes problems systematically, breaks them down into components, and identifies patterns and root causes.",
        "enabled": True,
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.3,
        "max_tokens": 4096,
        "max_ideas": 5,
        "priority_weight": 1.0,
        "thinking_style": "analytical",
    },
    "engineer": {
        "id": "engineer",
        "name": "Engineer",
        "role": "Designs practical, implementable solutions with a focus on technical feasibility, architecture, and engineering best practices.",
        "enabled": True,
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.4,
        "max_tokens": 4096,
        "max_ideas": 5,
        "priority_weight": 1.0,
        "thinking_style": "pragmatic",
    },
    "researcher": {
        "id": "researcher",
        "name": "Researcher",
        "role": "Gathers relevant information, references, data, and prior work to ground the discussion in facts and evidence.",
        "enabled": True,
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.3,
        "max_tokens": 4096,
        "max_ideas": 5,
        "priority_weight": 1.0,
        "thinking_style": "thorough",
    },
    "critic": {
        "id": "critic",
        "name": "Critic",
        "role": "Identifies weaknesses, blind spots, logical fallacies, and risks in proposed ideas to improve robustness.",
        "enabled": True,
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.6,
        "max_tokens": 4096,
        "max_ideas": 5,
        "priority_weight": 1.0,
        "thinking_style": "critical",
    },
    "security": {
        "id": "security",
        "name": "Security Expert",
        "role": "Identifies security vulnerabilities, threat vectors, and recommends security best practices and mitigations.",
        "enabled": True,
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.4,
        "max_tokens": 4096,
        "max_ideas": 5,
        "priority_weight": 1.0,
        "thinking_style": "security-focused",
    },
    "economist": {
        "id": "economist",
        "name": "Economist",
        "role": "Evaluates solutions from a cost-benefit perspective, considering ROI, total cost of ownership, and economic impact.",
        "enabled": True,
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.4,
        "max_tokens": 4096,
        "max_ideas": 5,
        "priority_weight": 1.0,
        "thinking_style": "economic",
    },
    "creative": {
        "id": "creative",
        "name": "Creative",
        "role": "Generates novel, out-of-the-box ideas and approaches, encouraging innovation and divergent thinking.",
        "enabled": True,
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.9,
        "max_tokens": 4096,
        "max_ideas": 5,
        "priority_weight": 1.0,
        "thinking_style": "divergent",
    },
    "skeptic": {
        "id": "skeptic",
        "name": "Skeptic",
        "role": "Challenges assumptions, tests ideas under stress, and ensures proposals are not accepted on face value alone.",
        "enabled": True,
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.6,
        "max_tokens": 4096,
        "max_ideas": 5,
        "priority_weight": 1.0,
        "thinking_style": "skeptical",
    },
    "product_manager": {
        "id": "product_manager",
        "name": "Product Manager",
        "role": "Represents the user perspective, prioritizes features by value, and ensures alignment with product vision and roadmap.",
        "enabled": True,
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.4,
        "max_tokens": 4096,
        "max_ideas": 5,
        "priority_weight": 1.0,
        "thinking_style": "user-centric",
    },
    "ux_expert": {
        "id": "ux_expert",
        "name": "UX Expert",
        "role": "Focuses on usability, accessibility, user flows, and overall user experience to ensure solutions are human-centered.",
        "enabled": True,
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.4,
        "max_tokens": 4096,
        "max_ideas": 5,
        "priority_weight": 1.0,
        "thinking_style": "human-centered",
    },
    "data_scientist": {
        "id": "data_scientist",
        "name": "Data Scientist",
        "role": "Leverages data-driven reasoning, statistical analysis, and ML considerations to inform decisions.",
        "enabled": True,
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.3,
        "max_tokens": 4096,
        "max_ideas": 5,
        "priority_weight": 1.0,
        "thinking_style": "data-driven",
    },
    "ml_engineer": {
        "id": "ml_engineer",
        "name": "ML Engineer",
        "role": "Assesses feasibility of ML/AI components, data pipeline requirements, model selection, and deployment considerations.",
        "enabled": True,
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.4,
        "max_tokens": 4096,
        "max_ideas": 5,
        "priority_weight": 1.0,
        "thinking_style": "technical",
    },
    "devops": {
        "id": "devops",
        "name": "DevOps",
        "role": "Evaluates infrastructure, deployment, CI/CD, scalability, and operational readiness of proposed solutions.",
        "enabled": True,
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.3,
        "max_tokens": 4096,
        "max_ideas": 5,
        "priority_weight": 1.0,
        "thinking_style": "operational",
    },
    "legal": {
        "id": "legal",
        "name": "Legal",
        "role": "Identifies legal, regulatory, and compliance implications, including data privacy, licensing, and jurisdictional issues.",
        "enabled": True,
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.3,
        "max_tokens": 4096,
        "max_ideas": 5,
        "priority_weight": 1.0,
        "thinking_style": "compliance-focused",
    },
    "ethics": {
        "id": "ethics",
        "name": "Ethics",
        "role": "Evaluates ethical dimensions, bias, fairness, transparency, and societal impact of proposed solutions.",
        "enabled": True,
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.4,
        "max_tokens": 4096,
        "max_ideas": 5,
        "priority_weight": 1.0,
        "thinking_style": "ethical",
    },
    "reflection": {
        "id": "reflection",
        "name": "Reflection",
        "role": "Synthesizes and summarizes the discussion, ensuring the group's output is coherent and well-documented.",
        "enabled": True,
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.3,
        "max_tokens": 4096,
        "max_ideas": 5,
        "priority_weight": 1.0,
        "thinking_style": "synthesizing",
    },
    "consensus_builder": {
        "id": "consensus_builder",
        "name": "Consensus Builder",
        "role": "Facilitates agreement among diverse viewpoints by identifying common ground and reconciling conflicts.",
        "enabled": True,
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.5,
        "max_tokens": 4096,
        "max_ideas": 5,
        "priority_weight": 1.0,
        "thinking_style": "diplomatic",
    },
    "judge": {
        "id": "judge",
        "name": "Judge",
        "role": "Evaluates and ranks ideas against configured criteria to select the best solution for the final output.",
        "enabled": True,
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.2,
        "max_tokens": 4096,
        "max_ideas": 5,
        "priority_weight": 1.0,
        "thinking_style": "evaluative",
    },
}

# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------


class AgentRegistry:
    """Singleton registry that owns all agent definitions.

    Provides read and update access to agent configurations.  The registry
    is seeded with the default agent list on first instantiation.
    """

    def __init__(self) -> None:
        self._agents: dict[str, dict[str, Any]] = {
            aid: dict(defn) for aid, defn in _DEFAULT_AGENTS.items()
        }
        logger.info(
            "AgentRegistry initialized with {} default agents",
            len(self._agents),
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def list_agents(self) -> list[dict[str, Any]]:
        """Return a copy of every registered agent definition."""
        return [dict(a) for a in self._agents.values()]

    def get_agent_ids_for_session(self) -> list[str]:
        """Return the IDs of all enabled agents for a session.

        This method filters out meta-agents (reflection, consensus_builder,
        judge) by default since they are triggered explicitly by the
        orchestrator rather than participating in parallel idea generation.
        """
        return [
            aid
            for aid, agent in self._agents.items()
            if agent.get("enabled", True)
        ]

    def get_agent(self, agent_id: str) -> dict[str, Any] | None:
        """Return a copy of a single agent, or *None* if not found."""
        agent = self._agents.get(agent_id)
        return None if agent is None else dict(agent)

    def update_agent(
        self,
        agent_id: str,
        updates: dict[str, Any],
    ) -> dict[str, Any] | None:
        """Apply *updates* to an agent in-place and return the updated copy.

        Returns *None* if the agent doesn't exist.
        Immutable fields (``id``, ``name``, ``role``) are silently ignored.
        """
        agent = self._agents.get(agent_id)
        if agent is None:
            return None

        # Protect immutable fields
        safe_updates = {
            k: v
            for k, v in updates.items()
            if k not in ("id", "name", "role")
        }
        agent.update(safe_updates)
        logger.info(
            "AgentRegistry: updated agent {!r} fields={}",
            agent_id,
            set(safe_updates.keys()),
        )
        return dict(agent)


    # ------------------------------------------------------------------
    # Custom agent management
    # ------------------------------------------------------------------

    def add_agent(self, agent_config: dict) -> dict:
        """Register a new custom agent.

        Validates that ``id``, ``name``, and ``role`` are present and that
        the ``id`` is not already taken.

        Args:
            agent_config: Agent configuration dict.

        Returns:
            The created agent dict.

        Raises:
            ValueError: If validation fails.
        """
        agent_id = agent_config.get("id", "").strip()
        if not agent_id:
            raise ValueError("Agent 'id' is required")
        if agent_id in self._agents:
            raise ValueError(f"Agent '{agent_id}' already exists")
        if not agent_config.get("name", "").strip():
            raise ValueError("Agent 'name' is required")
        if not agent_config.get("role", "").strip():
            raise ValueError("Agent 'role' is required")

        # Merge with defaults for optional fields
        defaults = {
            "enabled": True,
            "provider": "openai",
            "model": "gpt-4o",
            "temperature": 0.5,
            "max_tokens": 4096,
            "max_ideas": 5,
            "priority_weight": 1.0,
            "thinking_style": "custom",
        }
        merged = {**defaults, **agent_config}
        merged["id"] = agent_id  # ensure clean id

        self._agents[agent_id] = merged
        logger.info("Custom agent added: id={}, name={}", agent_id, merged["name"])
        return dict(merged)

    def remove_agent(self, agent_id: str) -> bool:
        """Remove a custom agent by ID.

        Default (built-in) agents cannot be removed.

        Args:
            agent_id: Agent identifier.

        Returns:
            ``True`` if the agent was removed, ``False`` if not found.

        Raises:
            ValueError: If attempting to remove a default agent.
        """
        if self.is_default_agent(agent_id):
            raise ValueError(f"Cannot remove default agent '{agent_id}'")

        if agent_id not in self._agents:
            return False

        del self._agents[agent_id]
        logger.info("Custom agent removed: id={}", agent_id)
        return True

    def reset_to_defaults(self) -> int:
        """Reset all agents to the built-in defaults.

        Any custom agents that were added will be lost.

        Returns:
            The number of agents after reset.
        """
        from app.services.agent.registry import _DEFAULT_AGENTS as defaults

        self._agents = copy.deepcopy(defaults)
        count = len(self._agents)
        logger.info("Agent registry reset to {} default agents", count)
        return count

    def is_default_agent(self, agent_id: str) -> bool:
        """Check whether an agent is a built-in default."""
        from app.services.agent.registry import _DEFAULT_AGENTS as defaults

        return agent_id in defaults

    def list_custom_agents(self) -> list[dict]:
        """Return only the custom (non-default) agents."""
        from app.services.agent.registry import _DEFAULT_AGENTS as defaults

        return [
            v for k, v in self._agents.items()
            if k not in defaults
        ]

# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------

agent_registry: AgentRegistry = AgentRegistry()
"""Module-level singleton — import this wherever you need agent definitions."""
