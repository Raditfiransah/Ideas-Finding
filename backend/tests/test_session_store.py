"""Unit tests for SessionStore."""
import pytest
from datetime import datetime, timezone
from app.services.cache.session_store import SessionStore
from tests.helpers import create_test_session


class TestSessionStore:
    """SessionStore CRUD with in-memory fallback."""

    @pytest.fixture
    def store(self, redis_manager):
        store = SessionStore(redis_manager)
        store._local_cache = {}
        store._local_events = {}
        return store

    async def test_create_and_get(self, store):
        session = create_test_session()
        sid = await store.create(session)
        retrieved = await store.get(sid)
        assert retrieved is not None
        assert retrieved["id"] == sid
        assert retrieved["user_prompt"] == session["user_prompt"]

    async def test_get_nonexistent(self, store):
        result = await store.get("nonexistent-id")
        assert result is None

    async def test_update(self, store):
        session = create_test_session()
        sid = await store.create(session)
        updated = await store.update(sid, {"status": "completed"})
        assert updated is not None
        assert updated["status"] == "completed"
        # Verify persistence
        retrieved = await store.get(sid)
        assert retrieved["status"] == "completed"

    async def test_delete(self, store):
        session = create_test_session()
        sid = await store.create(session)
        assert await store.exists(sid) is True
        await store.delete(sid)
        assert await store.exists(sid) is False

    async def test_list(self, store):
        for i in range(3):
            s = create_test_session(user_prompt=f"Session {i}")
            await store.create(s)
        all_sessions = await store.list(limit=10)
        assert len(all_sessions) >= 3

    async def test_list_with_pagination(self, store):
        for i in range(5):
            s = create_test_session(user_prompt=f"Session {i}")
            await store.create(s)
        page1 = await store.list(skip=0, limit=2)
        assert len(page1) == 2
        page2 = await store.list(skip=2, limit=2)
        assert len(page2) == 2

    async def test_add_and_get_events(self, store):
        session = create_test_session()
        sid = await store.create(session)
        await store.add_event(sid, "test.event", {"data": 1})
        await store.add_event(sid, "test.event2", {"data": 2})
        events = await store.get_events(sid)
        assert len(events) == 2
        assert events[0]["event_type"] == "test.event"

    async def test_save_and_get_ideas(self, store):
        session = create_test_session()
        sid = await store.create(session)
        ideas = {
            "idea1": {"id": "idea1", "content": "Idea 1"},
            "idea2": {"id": "idea2", "content": "Idea 2"},
        }
        await store.save_ideas(sid, ideas)
        retrieved = await store.get_ideas(sid)
        assert len(retrieved) == 2
        assert retrieved["idea1"]["content"] == "Idea 1"
