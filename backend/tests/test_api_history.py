"""Integration tests for History API endpoints."""
from fastapi.testclient import TestClient


class TestHistoryAPI:
    """History endpoints."""

    def _create_session(self, client: TestClient) -> str:
        resp = client.post("/api/v1/sessions", json={"user_prompt": "History test"})
        return resp.json()["id"]

    def test_list_history_empty(self, client: TestClient):
        response = client.get("/api/v1/history")
        assert response.status_code == 200
        # May be empty or contain sessions
        assert isinstance(response.json(), list)

    def test_get_history_not_found(self, client: TestClient):
        response = client.get(
            "/api/v1/history/00000000-0000-0000-0000-000000000000"
        )
        assert response.status_code == 404

    def test_get_timeline_not_found(self, client: TestClient):
        response = client.get(
            "/api/v1/history/00000000-0000-0000-0000-000000000000/timeline"
        )
        assert response.status_code == 404

    def test_get_snapshots_for_session(self, client: TestClient):
        sid = self._create_session(client)
        response = client.get(f"/api/v1/history/{sid}/snapshots")
        # Session exists but may have no snapshots
        assert response.status_code == 200

    def test_replay_session(self, client: TestClient):
        sid = self._create_session(client)
        response = client.post(f"/api/v1/history/{sid}/replay")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_compare_session(self, client: TestClient):
        sid = self._create_session(client)
        response = client.post(f"/api/v1/history/{sid}/compare")
        assert response.status_code == 200
        assert isinstance(response.json(), list)
