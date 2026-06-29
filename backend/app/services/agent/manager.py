"""
Agent Manager — handles agent lifecycle, parallel execution, and status tracking.
"""

from __future__ import annotations

import asyncio
import json
from datetime import datetime
from typing import Any, Optional
from uuid import uuid4

from loguru import logger

from app.services.agent.registry import agent_registry
from app.services.agent.prompts import (
    format_idea_generation_prompt,
    format_cross_review_prompt,
    get_agent_profile,
    REFLECTION_TEMPLATE,
)
from app.services.llm import LLMFactory
from app.api.websocket import broadcast_to_session


class AgentManager:
    """
    Manages agent lifecycle — parallel execution, status tracking,
    and LLM integration.

    Usage:
        manager = AgentManager(session_id)
        ideas = await manager.generate_all_ideas(problem)
    """

    def __init__(self, session_id: str, websocket_enabled: bool = True):
        self.session_id = session_id
        self.websocket_enabled = websocket_enabled
        self._agent_status: dict[str, str] = {}
        self._agent_progress: dict[str, float] = {}

    async def _update_status(
        self,
        agent_id: str,
        status: str,
        progress: float = 0.0,
        message: str = "",
    ) -> None:
        """Update agent status and broadcast via WebSocket."""
        self._agent_status[agent_id] = status
        self._agent_progress[agent_id] = progress

        if self.websocket_enabled:
            try:
                await broadcast_to_session(self.session_id, {
                    "type": "agent.status_changed",
                    "agent_id": agent_id,
                    "status": status,
                    "progress": progress,
                    "message": message,
                    "timestamp": datetime.utcnow().isoformat(),
                })
            except Exception as e:
                logger.debug(f"WebSocket broadcast failed: {e}")

    async def _run_single_agent(
        self,
        agent_config: dict[str, Any],
        system_prompt: str,
        user_prompt: str,
    ) -> dict[str, Any]:
        """Run a single agent with its configured provider and return results."""
        agent_id = agent_config["id"]
        provider = agent_config.get("provider", "openai")
        model = agent_config.get("model", "gpt-4o")
        temperature = agent_config.get("temperature", 0.7)

        await self._update_status(
            agent_id, "thinking", 0.1, f"Starting with {provider}/{model}",
        )

        try:
            # Create LLM provider for this agent
            from app.services.llm.base import LLMConfig
            config = LLMConfig(
                model=model,
                temperature=temperature,
                max_tokens=agent_config.get("max_tokens", 4096),
                timeout=60,
            )

            llm = LLMFactory.create(provider, config)

            await self._update_status(agent_id, "thinking", 0.3, "Calling LLM...")

            # Get response
            response = await llm.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
            )

            await self._update_status(agent_id, "thinking", 0.8, "Parsing response...")

            # Parse JSON response
            result = self._parse_llm_response(response)

            await self._update_status(agent_id, "done", 1.0, "Complete")

            return {
                "agent_id": agent_id,
                "agent_name": agent_config.get("name", agent_id),
                "provider": provider,
                "model": model,
                "status": "success",
                "result": result,
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Agent '{agent_id}' failed: {e}")
            await self._update_status(agent_id, "error", 0.0, str(e))

            return {
                "agent_id": agent_id,
                "agent_name": agent_config.get("name", agent_id),
                "provider": provider,
                "model": model,
                "status": "error",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }

    def _parse_llm_response(self, response: str) -> Any:
        """Parse LLM response, handling markdown code blocks."""
        # Try direct JSON parse first
        text = response.strip()

        # Remove markdown code blocks if present
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        elif "```" in text:
            text = text.split("```")[1].split("```")[0].strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Try to find JSON array or object in the text
            import re
            array_match = re.search(r'\[[\s\S]*\]', text)
            if array_match:
                try:
                    return json.loads(array_match.group())
                except json.JSONDecodeError:
                    pass
            obj_match = re.search(r'\{[\s\S]*\}', text)
            if obj_match:
                try:
                    return json.loads(obj_match.group())
                except json.JSONDecodeError:
                    pass
            # Return raw text if all parsing fails
            return {"raw_response": text}

    async def generate_all_ideas(
        self,
        problem: dict[str, Any],
        agent_ids: Optional[list[str]] = None,
    ) -> list[dict[str, Any]]:
        """
        Run all enabled agents in parallel to generate ideas.

        Args:
            problem: Problem understanding dict with problem, goal, constraints, etc.
            agent_ids: Optional list of agent IDs to use. If None, uses all enabled.

        Returns:
            List of results from each agent with their ideas.
        """
        if agent_ids is None:
            agent_ids = agent_registry.get_agent_ids_for_session()

        logger.info(f"Generating ideas with {len(agent_ids)} agents: {agent_ids}")

        await self._broadcast_event("idea_generation.started", {
            "total_agents": len(agent_ids),
            "agents": agent_ids,
        })

        tasks = []
        for agent_id in agent_ids:
            agent_config = agent_registry.get_agent(agent_id)
            if not agent_config or not agent_config.get("enabled", True):
                continue

            system_prompt, user_prompt = format_idea_generation_prompt(
                agent_id=agent_id,
                problem=problem,
                num_ideas=agent_config.get("max_ideas", 3),
            )

            tasks.append(self._run_single_agent(agent_config, system_prompt, user_prompt))

        # Run all agents in parallel
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Process results
        ideas = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Agent task failed: {result}")
                continue
            if result.get("status") == "success" and result.get("result"):
                agent_ideas = result["result"]
                if isinstance(agent_ideas, list):
                    for idea in agent_ideas:
                        idea["agent_id"] = result["agent_id"]
                        idea["agent_name"] = result["agent_name"]
                        idea["provider"] = result["provider"]
                        idea["model"] = result["model"]
                        idea["idea_id"] = str(uuid4())
                        ideas.append(idea)
                        # Broadcast each idea
                        asyncio.ensure_future(self._broadcast_event("agent.idea_generated", {
                            "agent_id": result["agent_id"],
                            "idea_id": idea.get("idea_id"),
                            "title": idea.get("title", "Untitled"),
                            "confidence": idea.get("confidence", 0.0),
                            "summary": idea.get("summary", "")[:200],
                        }))

        logger.info(f"Generated {len(ideas)} ideas from {len(agent_ids)} agents")

        await self._broadcast_event("idea_generation.completed", {
            "total_ideas": len(ideas),
            "total_agents": len(agent_ids),
        })

        return ideas

    async def cross_review_all(
        self,
        ideas: list[dict[str, Any]],
        agent_ids: Optional[list[str]] = None,
    ) -> list[dict[str, Any]]:
        """
        Run cross review: each enabled agent reviews ideas from other agents.

        Each agent reviews up to 3 ideas from different agents.
        """
        if not ideas:
            return []

        if agent_ids is None:
            agent_ids = agent_registry.get_agent_ids_for_session()

        # Exclude reflection, consensus_builder, judge from cross review
        reviewer_ids = [aid for aid in agent_ids if aid not in
                        ("reflection", "consensus_builder", "judge")]

        if not reviewer_ids:
            reviewer_ids = agent_ids[:3]

        logger.info(f"Cross review with {len(reviewer_ids)} reviewers")

        await self._broadcast_event("cross_review.started", {
            "total_reviewers": len(reviewer_ids),
            "total_ideas": len(ideas),
        })

        tasks = []
        for agent_id in reviewer_ids[:5]:  # Max 5 reviewers
            agent_config = agent_registry.get_agent(agent_id)
            if not agent_config:
                continue

            # Pick ideas from OTHER agents
            other_ideas = [i for i in ideas if i.get("agent_id") != agent_id]
            if not other_ideas:
                other_ideas = ideas[:3]

            # Review up to 3 ideas
            for idea in other_ideas[:3]:
                system_prompt, user_prompt = format_cross_review_prompt(agent_id, idea)
                tasks.append((agent_config, system_prompt, user_prompt, idea.get("idea_id", "")))

        # Run reviews in parallel
        review_tasks = []
        for agent_config, sys_prompt, user_prompt, target_id in tasks:
            review_tasks.append(self._run_single_agent(agent_config, sys_prompt, user_prompt))

        results = await asyncio.gather(*review_tasks, return_exceptions=True)

        reviews = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                continue
            if result.get("status") == "success" and result.get("result"):
                review_data = result["result"]
                if isinstance(review_data, dict):
                    review_data["reviewer"] = result["agent_id"]
                    review_data["reviewer_name"] = result["agent_name"]
                    # Get target idea ID from the corresponding task
                    if i < len(tasks):
                        review_data["target_idea_id"] = tasks[i][3]
                    reviews.append(review_data)

        logger.info(f"Completed {len(reviews)} cross reviews")

        await self._broadcast_event("cross_review.completed", {
            "total_reviews": len(reviews),
        })

        return reviews

    async def run_reflection(
        self,
        state: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Run the reflection agent to analyze the deliberation state.

        Returns reflection result with status (ready_for_fusion or needs_revision).
        """
        agent_config = agent_registry.get_agent("reflection")
        if not agent_config:
            return {"status": "ready_for_fusion", "blind_spots": [], "recommendations": []}

        provider = agent_config.get("provider", "openai")
        model = agent_config.get("model", "gpt-4o")

        # Count stats
        ideas = state.get("ideas", [])
        clusters = state.get("clusters", [])
        reviews = state.get("cross_reviews", [])
        iteration = state.get("iteration_count", 0)
        max_iterations = state.get("max_iterations", 3)
        problem = state.get("problem_understanding", {}).get("problem", "")

        system_prompt = "You are a Reflection Agent. Analyze the deliberation process and identify blind spots."

        user_prompt = REFLECTION_TEMPLATE.format(
            num_ideas=len(ideas),
            num_clusters=len(clusters),
            num_reviews=len(reviews),
            iteration=iteration,
            max_iterations=max_iterations,
            problem=problem,
        )

        await self._broadcast_event("reflection.started", {
            "iteration": iteration,
            "max_iterations": max_iterations,
        })

        try:
            from app.services.llm.base import LLMConfig
            config = LLMConfig(model=model, temperature=0.3, max_tokens=2048)
            llm = LLMFactory.create(provider, config)
            response = await llm.generate(system_prompt, user_prompt)
            result = self._parse_llm_response(response)

            if isinstance(result, dict):
                result.setdefault("status", "ready_for_fusion")
                result.setdefault("blind_spots", [])
                result.setdefault("weak_assumptions", [])
                result.setdefault("recommendations", [])
            else:
                result = {"status": "ready_for_fusion", "blind_spots": [], "recommendations": []}

        except Exception as e:
            logger.error(f"Reflection failed: {e}")
            result = {"status": "ready_for_fusion", "blind_spots": [], "error": str(e)}

        logger.info(f"Reflection result: {result.get('status')}")

        await self._broadcast_event("reflection.completed", {
            "status": result.get("status"),
            "blind_spots": result.get("blind_spots", []),
        })

        return result

    async def _broadcast_event(self, event_type: str, data: dict) -> None:
        """Broadcast event via WebSocket if enabled."""
        if not self.websocket_enabled:
            return
        try:
            await broadcast_to_session(self.session_id, {
                "type": event_type,
                **data,
                "timestamp": datetime.utcnow().isoformat(),
            })
        except Exception:
            pass

    def get_status_summary(self) -> dict:
        """Get current status of all agents."""
        return {
            "agents": self._agent_status,
            "progress": self._agent_progress,
        }
