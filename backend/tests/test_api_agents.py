"""Integration tests for Agents API endpoints."""
import pytest
from fastapi.testclient import TestClient


class TestAgentList:
    """Agent list and detail endpoints."""

    def test_list_agents(self, client: TestClient):
        response = client.get("/api/v1/agents")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 18
        agent_ids = [a["id"] for a in data]
        assert "analyst" in agent_ids
        assert "engineer" in agent_ids

    def test_get_agent(self, client: TestClient):
        response = client.get("/api/v1/agents/analyst")
        assert response.status_code == 200
        assert response.json()["name"] == "Analyst"

    def test_get_agent_not_found(self, client: TestClient):
        response = client.get("/api/v1/agents/nonexistent")
        assert response.status_code == 404

    def test_list_custom_agents(self, client: TestClient):
        response = client.get("/api/v1/agents/custom")
        assert response.status_code == 200
        assert response.json() == []


class TestAgentCreate:
    """Custom agent creation."""

    def test_create_agent(self, client: TestClient):
        response = client.post("/api/v1/agents", json={
            "id": "my_custom_agent",
            "name": "My Custom Agent",
            "role": "A custom agent for testing",
        })
        assert response.status_code == 201
        assert response.json()["id"] == "my_custom_agent"

    def test_create_agent_duplicate(self, client: TestClient):
        client.post("/api/v1/agents", json={
            "id": "dup_agent",
            "name": "Dup",
            "role": "Test duplicate",
        })
        response = client.post("/api/v1/agents", json={
            "id": "dup_agent",
            "name": "Dup Again",
            "role": "Should fail",
        })
        assert response.status_code == 400

    def test_create_agent_missing_id(self, client: TestClient):
        response = client.post("/api/v1/agents", json={
            "name": "No ID",
            "role": "Missing id field",
        })
        assert response.status_code == 422  # Pydantic validation

    def test_create_agent_invalid_id_pattern(self, client: TestClient):
        response = client.post("/api/v1/agents", json={
            "id": "Invalid ID With Spaces",
            "name": "Invalid",
            "role": "Bad id pattern",
        })
        assert response.status_code == 422


class TestAgentUpdate:
    """Agent update endpoints."""

    def test_update_agent(self, client: TestClient):
        response = client.patch("/api/v1/agents/analyst", json={
            "temperature": 0.9,
            "max_tokens": 8192,
        })
        assert response.status_code == 200
        assert response.json()["temperature"] == 0.9
        assert response.json()["max_tokens"] == 8192

    def test_update_agent_provider(self, client: TestClient):
        response = client.patch("/api/v1/agents/analyst/provider", json={
            "provider": "anthropic",
            "model": "claude-sonnet-4-20250514",
        })
        assert response.status_code == 200
        assert response.json()["provider"] == "anthropic"

    def test_update_not_found(self, client: TestClient):
        response = client.patch("/api/v1/agents/nonexistent", json={"temperature": 0.5})
        assert response.status_code == 404


class TestAgentDelete:
    """Agent deletion."""

    def test_delete_custom_agent(self, client: TestClient):
        # Create first
        client.post("/api/v1/agents", json={
            "id": "to_delete",
            "name": "To Delete",
            "role": "Will be deleted",
        })
        response = client.delete("/api/v1/agents/to_delete")
        assert response.status_code == 204

    def test_delete_default_agent_fails(self, client: TestClient):
        response = client.delete("/api/v1/agents/analyst")
        assert response.status_code == 400

    def test_delete_not_found(self, client: TestClient):
        response = client.delete("/api/v1/agents/nonexistent")
        assert response.status_code == 404


class TestAgentReset:
    """Agent reset endpoint."""

    def test_reset_agents(self, client: TestClient):
        # Add custom agent
        client.post("/api/v1/agents", json={
            "id": "custom_before_reset",
            "name": "Custom",
            "role": "Will be lost",
        })
        # Modify default
        client.patch("/api/v1/agents/analyst", json={"temperature": 0.9})

        # Reset
        response = client.post("/api/v1/agents/reset")
        assert response.status_code == 200
        assert response.json()["agents_reset"] == 18

        # Verify custom agent gone
        assert client.get("/api/v1/agents/custom").json() == []

        # Verify analyst back to defaults
        analyst = client.get("/api/v1/agents/analyst").json()
        assert analyst["temperature"] == 0.3  # original default
