"""Unit tests for AgentRegistry."""
import pytest
from app.services.agent.registry import agent_registry


class TestAgentRegistry:
    """AgentRegistry CRUD, including custom agent operations."""

    def test_list_agents(self):
        agents = agent_registry.list_agents()
        assert len(agents) == 18  # 18 default agents
        assert any(a["id"] == "analyst" for a in agents)

    def test_get_agent(self):
        agent = agent_registry.get_agent("analyst")
        assert agent is not None
        assert agent["name"] == "Analyst"
        assert agent["role"] != ""

    def test_get_nonexistent(self):
        assert agent_registry.get_agent("nonexistent") is None

    def test_update_agent(self):
        result = agent_registry.update_agent("analyst", {"temperature": 0.7})
        assert result is not None
        assert result["temperature"] == 0.7
        # Verify immutable fields are protected
        result = agent_registry.update_agent("analyst", {"id": "hacker"})
        assert result["id"] == "analyst"

    def test_add_custom_agent(self):
        config = {
            "id": "test_agent_1",
            "name": "Test Agent",
            "role": "A test agent",
        }
        agent = agent_registry.add_agent(config)
        assert agent["id"] == "test_agent_1"
        assert agent["name"] == "Test Agent"
        # Verify listed
        assert agent_registry.get_agent("test_agent_1") is not None

    def test_add_agent_duplicate_id(self):
        with pytest.raises(ValueError, match="already exists"):
            agent_registry.add_agent({
                "id": "analyst",
                "name": "Dup",
                "role": "Duplicate",
            })

    def test_add_agent_missing_id(self):
        with pytest.raises(ValueError, match="id"):
            agent_registry.add_agent({"name": "NoID", "role": "Test"})

    def test_add_agent_missing_name(self):
        with pytest.raises(ValueError, match="name"):
            agent_registry.add_agent({"id": "no_name", "role": "Test"})

    def test_remove_custom_agent(self):
        agent_registry.add_agent({
            "id": "removable",
            "name": "Removable",
            "role": "Testing removal",
        })
        assert agent_registry.remove_agent("removable") is True
        assert agent_registry.get_agent("removable") is None

    def test_remove_default_agent_raises(self):
        with pytest.raises(ValueError, match="default"):
            agent_registry.remove_agent("analyst")

    def test_remove_nonexistent_agent(self):
        assert agent_registry.remove_agent("nonexistent") is False

    def test_is_default_agent(self):
        assert agent_registry.is_default_agent("analyst") is True
        assert agent_registry.is_default_agent("engineer") is True
        assert agent_registry.is_default_agent("custom_foo") is False

    def test_reset_to_defaults(self):
        agent_registry.add_agent({
            "id": "temp_agent",
            "name": "Temp",
            "role": "Will be removed",
        })
        count = agent_registry.reset_to_defaults()
        assert count == 18
        assert agent_registry.get_agent("temp_agent") is None

    def test_list_custom_agents(self):
        agent_registry.add_agent({
            "id": "custom1",
            "name": "Custom 1",
            "role": "Test",
        })
        agent_registry.add_agent({
            "id": "custom2",
            "name": "Custom 2",
            "role": "Test",
        })
        custom = agent_registry.list_custom_agents()
        assert len(custom) == 2
        assert all(a["id"] not in ("analyst", "engineer") for a in custom)
