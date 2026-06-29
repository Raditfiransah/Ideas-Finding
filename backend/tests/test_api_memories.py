"""Integration tests for Memories API endpoints."""
from fastapi.testclient import TestClient


class TestMemoriesAPI:
    """Memories endpoints."""

    def _create_session(self, client: TestClient) -> str:
        resp = client.post("/api/v1/sessions", json={"user_prompt": "Memory test"})
        return resp.json()["id"]

    def test_list_memories_empty(self, client: TestClient):
        sid = self._create_session(client)
        response = client.get(f"/api/v1/sessions/{sid}/memories")
        assert response.status_code == 200
        assert response.json() == []

    def test_get_memory_not_found(self, client: TestClient):
        sid = self._create_session(client)
        response = client.get(
            f"/api/v1/sessions/{sid}/memories/00000000-0000-0000-0000-000000000000"
        )
        assert response.status_code == 404

    def test_search_memories(self, client: TestClient):
        sid = self._create_session(client)
        response = client.get(
            f"/api/v1/sessions/{sid}/memories/search",
            params={"q": "test query"},
        )
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_consolidate_memories(self, client: TestClient):
        sid = self._create_session(client)
        response = client.post(f"/api/v1/sessions/{sid}/memories/consolidate")
        # May be 200 with null or a memory entry
        assert response.status_code == 200

    def test_get_context(self, client: TestClient):
        sid = self._create_session(client)
        response = client.get(
            f"/api/v1/sessions/{sid}/memories/context",
            params={"q": "test"},
        )
        assert response.status_code == 200
        assert isinstance(response.json(), str)
