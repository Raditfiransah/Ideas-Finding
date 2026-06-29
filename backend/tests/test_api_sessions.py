"""Integration tests for Sessions API endpoints."""
import pytest
from fastapi.testclient import TestClient


class TestSessionCRUD:
    """Session CRUD endpoints."""

    def test_create_session(self, client: TestClient):
        response = client.post("/api/v1/sessions", json={
            "user_prompt": "Test deliberation",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["user_prompt"] == "Test deliberation"
        assert data["status"] == "pending"
        assert "id" in data

    def test_list_sessions(self, client: TestClient):
        # Create a session first
        client.post("/api/v1/sessions", json={"user_prompt": "Session 1"})
        client.post("/api/v1/sessions", json={"user_prompt": "Session 2"})

        response = client.get("/api/v1/sessions")
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 2

    def test_get_session(self, client: TestClient):
        create_resp = client.post("/api/v1/sessions", json={"user_prompt": "Get test"})
        sid = create_resp.json()["id"]

        response = client.get(f"/api/v1/sessions/{sid}")
        assert response.status_code == 200
        assert response.json()["id"] == sid

    def test_get_session_not_found(self, client: TestClient):
        response = client.get("/api/v1/sessions/00000000-0000-0000-0000-000000000000")
        assert response.status_code == 404

    def test_update_session(self, client: TestClient):
        create_resp = client.post("/api/v1/sessions", json={"user_prompt": "Update test"})
        sid = create_resp.json()["id"]

        # Updating non-immutable metadata fields
        response = client.patch(f"/api/v1/sessions/{sid}", json={"max_iterations": 5})
        assert response.status_code == 200
        assert response.json()["max_iterations"] == 5

    def test_delete_session(self, client: TestClient):
        create_resp = client.post("/api/v1/sessions", json={"user_prompt": "Delete test"})
        sid = create_resp.json()["id"]

        response = client.delete(f"/api/v1/sessions/{sid}")
        assert response.status_code == 204

        # Verify deleted
        get_resp = client.get(f"/api/v1/sessions/{sid}")
        assert get_resp.status_code == 404


class TestSessionStateTransitions:
    """Session state transition endpoints."""

    def test_start_session(self, client: TestClient):
        create_resp = client.post("/api/v1/sessions", json={"user_prompt": "Start test"})
        sid = create_resp.json()["id"]

        response = client.post(f"/api/v1/sessions/{sid}/start")
        assert response.status_code == 200
        assert response.json()["status"] in ("understanding", "completed", "running")

    def test_pause_resume_session(self, client: TestClient):
        create_resp = client.post("/api/v1/sessions", json={"user_prompt": "Pause test"})
        sid = create_resp.json()["id"]

        # Start first
        client.post(f"/api/v1/sessions/{sid}/start")

        # Check session status — if background task completed already, skip
        status_resp = client.get(f"/api/v1/sessions/{sid}")
        current_status = status_resp.json()["status"]
        if current_status in ("completed", "failed"):
            pytest.skip("Background task completed before pause could be tested")

        # Pause
        pause_resp = client.post(f"/api/v1/sessions/{sid}/pause")
        assert pause_resp.status_code == 200
        assert pause_resp.json()["status"] == "paused"

        # Resume
        resume_resp = client.post(f"/api/v1/sessions/{sid}/resume")
        assert resume_resp.status_code == 200

    def test_cancel_session(self, client: TestClient):
        create_resp = client.post("/api/v1/sessions", json={"user_prompt": "Cancel test"})
        sid = create_resp.json()["id"]

        response = client.post(f"/api/v1/sessions/{sid}/cancel")
        assert response.status_code == 200
        assert response.json()["status"] == "failed"

    def test_start_invalid_status(self, client: TestClient):
        """Starting a completed session should fail."""
        create_resp = client.post("/api/v1/sessions", json={"user_prompt": "Invalid start"})
        sid = create_resp.json()["id"]

        # Complete the session via a deliberate run
        client.post(f"/api/v1/sessions/{sid}/start")
        # Wait briefly for background task to finish
        import time
        time.sleep(2)
        resp = client.get(f"/api/v1/sessions/{sid}")
        assert resp.json()["status"] == "completed"

        # Try to start again (should fail since it's COMPLETED now)
        response = client.post(f"/api/v1/sessions/{sid}/start")
        assert response.status_code == 409
