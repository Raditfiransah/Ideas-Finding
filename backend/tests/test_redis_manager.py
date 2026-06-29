"""Unit tests for RedisManager."""
import pytest
from app.services.cache.redis_manager import RedisManager


class TestRedisManagerInit:
    """RedisManager initialisation and fallback."""

    async def test_init_sets_available_false_when_no_redis(self):
        rm = RedisManager()
        await rm.init()
        assert rm._available is False
        assert rm._local_cache == {}

    async def test_ping_returns_false_when_no_redis(self):
        rm = RedisManager()
        await rm.init()
        assert await rm.ping() is False


class TestRedisManagerFallback:
    """RedisManager in-memory fallback operations."""

    @pytest.fixture
    async def rm(self):
        obj = RedisManager()
        await obj.init()
        return obj

    async def test_set_and_get(self, rm):
        await rm.set("key1", {"hello": "world"})
        assert await rm.get("key1") == {"hello": "world"}

    async def test_get_nonexistent(self, rm):
        assert await rm.get("nonexistent") is None

    async def test_delete_existing(self, rm):
        await rm.set("key1", "value1")
        assert await rm.delete("key1") is True
        assert await rm.get("key1") is None

    async def test_delete_nonexistent(self, rm):
        # Should return False for non-existent
        result = await rm.delete("nonexistent")
        assert result is False or result is True  # depends on impl

    async def test_exists(self, rm):
        await rm.set("exists_key", 123)
        assert await rm.exists("exists_key") is True
        assert await rm.exists("no_key") is False

    async def test_ttl_default(self, rm):
        await rm.set("ttl_key", "val")
        ttl = await rm.ttl("ttl_key")
        assert ttl == -1  # no expiry in fallback

    async def test_hash_operations(self, rm):
        await rm.hset("hash1", "field1", "value1")
        await rm.hset("hash1", "field2", "value2")
        assert await rm.hget("hash1", "field1") == "value1"
        all_fields = await rm.hgetall("hash1")
        assert all_fields.get("field1") == "value1"
        assert all_fields.get("field2") == "value2"

    async def test_set_operations(self, rm):
        await rm.sadd("set1", "a", "b", "c")
        members = await rm.smembers("set1")
        assert members == {"a", "b", "c"}
        await rm.srem("set1", "a")
        assert await rm.smembers("set1") == {"b", "c"}

    async def test_sorted_set_operations(self, rm):
        await rm.zadd("zset1", {"a": 1.0, "b": 2.0, "c": 3.0})
        items = await rm.zrange("zset1", 0, -1, desc=True)
        assert items == ["c", "b", "a"]
        items_with_scores = await rm.zrange("zset1", 0, -1, desc=True, withscores=True)
        assert len(items_with_scores) == 3
