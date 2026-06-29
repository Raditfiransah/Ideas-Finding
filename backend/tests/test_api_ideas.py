"""Integration tests for Ideas API endpoints."""
from fastapi.testclient import TestClient


class TestIdeasAPI:
    """Ideas CRUD endpoints."""

    def _create_session(self, client: TestClient) -> str:
        resp = client.post("/api/v1/sessions", json={"user_prompt": "Ideas test"})
        return resp.json()["id"]

    def test_list_ideas_empty(self, client: TestClient):
        sid = self._create_session(client)
        response = client.get(f"/api/v1/sessions/{sid}/ideas")
        assert response.status_code == 200
        assert response.json() == []

    def test_get_idea_not_found(self, client: TestClient):
        sid = self._create_session(client)
        response = client.get(
            f"/api/v1/sessions/{sid}/ideas/00000000-0000-0000-0000-000000000000"
        )
        assert response.status_code == 404

    def test_search_ideas_empty(self, client: TestClient):
        sid = self._create_session(client)
        response = client.get(f"/api/v1/sessions/{sid}/ideas/search")
        assert response.status_code == 200
        assert response.json() == []
