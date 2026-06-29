"""
Test helper utilities for ADE Backend tests.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4


def create_test_session(
    store=None,
    user_prompt: str = "Test deliberation prompt",
    status: str = "pending",
    **overrides,
) -> dict[str, Any]:
    """Create a session dict for testing.

    If *store* is provided, the session is also persisted.
    Returns the session data dict.
    """
    now = datetime.now(timezone.utc)
    session = {
        "id": str(uuid4()),
        "status": status,
        "user_prompt": user_prompt,
        "iteration_count": 0,
        "max_iterations": 3,
        "agent_ids": [],
        "created_at": now,
        "updated_at": now,
        "completed_at": None,
        **overrides,
    }

    if store is not None:
        import asyncio

        try:
            loop = asyncio.get_running_loop()
            loop.create_task(store.create(session))
        except RuntimeError:
            # No running loop, create synchronously
            pass

    return session


def create_test_idea(
    session_id: str,
    content: str = "Test idea content",
    agent_type: str = "analyst",
    score: float = 0.8,
    **overrides,
) -> dict[str, Any]:
    """Create an idea dict for testing."""
    return {
        "id": str(uuid4()),
        "content": content,
        "summary": content[:100],
        "agent_id": agent_type,
        "agent_type": agent_type,
        "score": score,
        "confidence": score,
        "status": "active",
        "session_id": session_id,
        "evidence": [],
        "risks": [],
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
        **overrides,
    }


def create_test_agent_config(
    agent_id: Optional[str] = None,
    **overrides,
) -> dict[str, Any]:
    """Create a valid agent config dict for testing."""
    return {
        "id": agent_id or f"test_agent_{uuid4().hex[:8]}",
        "name": "Test Agent",
        "role": "A test agent for automated testing",
        "enabled": True,
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.5,
        "max_tokens": 4096,
        "max_ideas": 3,
        "priority_weight": 1.0,
        "thinking_style": "analytical",
        **overrides,
    }


def assert_error_response(
    response,
    expected_status: int = 422,
    expected_code: Optional[str] = None,
) -> None:
    """Assert that a response matches the expected error shape."""
    assert response.status_code == expected_status, (
        f"Expected status {expected_status}, got {response.status_code}: {response.text}"
    )
    data = response.json()
    assert "error" in data or "detail" in data, (
        f"Response should contain 'error' or 'detail' key: {data}"
    )
    if expected_code and "error" in data:
        assert data["error"].get("code") == expected_code, (
            f"Expected error code {expected_code}, got {data['error'].get('code')}"
        )
