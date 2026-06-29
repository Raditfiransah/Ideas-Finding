"""
Redis connection pool manager with in-memory fallback.

Provides a singleton-style async Redis client with automatic connection
pool management.  If Redis is unreachable at startup the manager degrades
gracefully to an in-memory dictionary store so the application can still
serve requests (albeit without persistence).
"""

from __future__ import annotations

import json
from typing import Any, Optional

from loguru import logger

from app.core.config import settings


class RedisManager:
    """Async Redis client wrapper with connection pooling and fallback.

    Usage::

        redis_manager = RedisManager()
        await redis_manager.init()
        # ... use redis_manager.set/get/delete ...
        await redis_manager.close()

    When *available* is ``False`` all mutating operations store values in
    ``_local_cache`` and return immediately — no external dependency errors
    are raised.
    """

    def __init__(self) -> None:
        self._pool: Any = None
        self._redis: Any = None
        self._available: bool = False
        self._local_cache: dict[str, str] = {}
        """In-memory fallback store used when Redis is not available."""

    # ── Lifecycle ────────────────────────────────────────────────────────

    async def init(self) -> None:
        """Create the connection pool and verify connectivity.

        If the connection fails the manager falls back to ``_local_cache``
        and logs a warning.
        """
        import redis.asyncio as aioredis

        try:
            self._pool = aioredis.ConnectionPool.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                max_connections=20,
            )
            self._redis = aioredis.Redis.from_pool(self._pool)  # type: ignore[arg-type]
            await self._redis.ping()
            self._available = True
            logger.info("Redis connection established: {}", settings.REDIS_URL)
        except Exception as exc:
            logger.warning(
                "Redis unavailable — falling back to in-memory store: {}",
                exc,
            )
            self._available = False

    async def close(self) -> None:
        """Close the connection pool and release all resources."""
        if self._redis is not None:
            await self._redis.aclose()
        if self._pool is not None:
            await self._pool.disconnect()
        self._available = False
        logger.info("Redis connection closed")

    async def ping(self) -> bool:
        """Return ``True`` if Redis is reachable, ``False`` otherwise."""
        if not self._available or self._redis is None:
            return False
        try:
            return await self._redis.ping()
        except Exception:
            return False

    # ── Key-value operations ─────────────────────────────────────────────

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> None:
        """Set a key to a JSON-encoded value with optional TTL (seconds).

        Falls back to ``_local_cache`` when Redis is not available.
        """
        dumped = json.dumps(value, default=str)
        if self._available and self._redis is not None:
            try:
                await self._redis.set(key, dumped, ex=ttl)
                return
            except Exception as exc:
                logger.warning("Redis set failed, falling back: {}", exc)
        self._local_cache[key] = dumped

    async def get(self, key: str) -> Optional[Any]:
        """Retrieve and JSON-decode a value by key.

        Returns ``None`` when the key does not exist.
        """
        if self._available and self._redis is not None:
            try:
                raw = await self._redis.get(key)
                return json.loads(raw) if raw is not None else None
            except Exception as exc:
                logger.warning("Redis get failed, falling back: {}", exc)
        raw = self._local_cache.get(key)
        return json.loads(raw) if raw is not None else None

    async def delete(self, key: str) -> bool:
        """Delete a key.  Returns ``True`` if the key existed."""
        existed = False
        if self._available and self._redis is not None:
            try:
                existed = bool(await self._redis.delete(key))
            except Exception as exc:
                logger.warning("Redis delete failed, falling back: {}", exc)
        if key in self._local_cache:
            existed = True
            del self._local_cache[key]
        return existed

    async def exists(self, key: str) -> bool:
        """Check whether *key* exists."""
        if self._available and self._redis is not None:
            try:
                return bool(await self._redis.exists(key))
            except Exception as exc:
                logger.warning("Redis exists failed, falling back: {}", exc)
        return key in self._local_cache

    async def expire(self, key: str, ttl: int) -> bool:
        """Set a TTL (seconds) on an existing key."""
        if self._available and self._redis is not None:
            try:
                return bool(await self._redis.expire(key, ttl))
            except Exception:
                return False
        return False

    async def ttl(self, key: str) -> int:
        """Return remaining TTL in seconds.  ``-1`` means no expiry; ``-2`` means key gone."""
        if self._available and self._redis is not None:
            try:
                return await self._redis.ttl(key)
            except Exception:
                return -2
        return -1

    async def keys(self, pattern: str = "*") -> list[str]:
        """Return keys matching a glob pattern."""
        if self._available and self._redis is not None:
            try:
                return [k for k in await self._redis.keys(pattern)]
            except Exception as exc:
                logger.warning("Redis keys failed, falling back: {}", exc)
        return [k for k in self._local_cache if _match_glob(pattern, k)]

    # ── Hash operations ──────────────────────────────────────────────────

    async def hset(
        self,
        name: str,
        key: str,
        value: Any,
    ) -> None:
        """Set a field in a hash."""
        dumped = json.dumps(value, default=str)
        if self._available and self._redis is not None:
            try:
                await self._redis.hset(name, key, dumped)
                return
            except Exception as exc:
                logger.warning("Redis hset failed, falling back: {}", exc)
        # fallback: store hash as JSON under {name}:{key}
        self._local_cache[f"{name}:{key}"] = dumped

    async def hget(self, name: str, key: str) -> Optional[Any]:
        """Get a field from a hash."""
        if self._available and self._redis is not None:
            try:
                raw = await self._redis.hget(name, key)
                return json.loads(raw) if raw is not None else None
            except Exception as exc:
                logger.warning("Redis hget failed, falling back: {}", exc)
        raw = self._local_cache.get(f"{name}:{key}")
        return json.loads(raw) if raw is not None else None

    async def hgetall(self, name: str) -> dict[str, Any]:
        """Return all fields of a hash as a dict."""
        if self._available and self._redis is not None:
            try:
                raw = await self._redis.hgetall(name)
                return {k: json.loads(v) for k, v in raw.items()}
            except Exception as exc:
                logger.warning("Redis hgetall failed, falling back: {}", exc)
        result = {}
        prefix = f"{name}:"
        for k, v in self._local_cache.items():
            if k.startswith(prefix):
                result[k[len(prefix) :]] = json.loads(v)
        return result

    async def hdel(self, name: str, *keys: str) -> int:
        """Delete fields from a hash. Returns number of fields removed."""
        removed = 0
        if self._available and self._redis is not None:
            try:
                removed = await self._redis.hdel(name, *keys)
            except Exception as exc:
                logger.warning("Redis hdel failed, falling back: {}", exc)
        prefix = f"{name}:"
        for field in keys:
            if f"{name}:{field}" in self._local_cache:
                del self._local_cache[f"{name}:{field}"]
                removed += 1
        return removed

    # ── Set operations ───────────────────────────────────────────────────

    async def sadd(self, name: str, *values: str) -> int:
        """Add members to a set."""
        added = 0
        if self._available and self._redis is not None:
            try:
                added = await self._redis.sadd(name, *values)
            except Exception as exc:
                logger.warning("Redis sadd failed, falling back: {}", exc)
        set_key = f"_set:{name}"
        if set_key not in self._local_cache:
            self._local_cache[set_key] = json.dumps([])
        current: list[str] = json.loads(self._local_cache[set_key])
        for v in values:
            if v not in current:
                current.append(v)
                added += 1
        self._local_cache[set_key] = json.dumps(current)
        return added

    async def smembers(self, name: str) -> set[str]:
        """Return all members of a set."""
        if self._available and self._redis is not None:
            try:
                return await self._redis.smembers(name)
            except Exception as exc:
                logger.warning("Redis smembers failed, falling back: {}", exc)
        set_key = f"_set:{name}"
        if set_key in self._local_cache:
            return set(json.loads(self._local_cache[set_key]))
        return set()

    async def srem(self, name: str, *values: str) -> int:
        """Remove members from a set."""
        removed = 0
        if self._available and self._redis is not None:
            try:
                removed = await self._redis.srem(name, *values)
            except Exception as exc:
                logger.warning("Redis srem failed, falling back: {}", exc)
        set_key = f"_set:{name}"
        if set_key in self._local_cache:
            current: list[str] = json.loads(self._local_cache[set_key])
            for v in values:
                if v in current:
                    current.remove(v)
                    removed += 1
            self._local_cache[set_key] = json.dumps(current)
        return removed

    # ── Sorted set operations ────────────────────────────────────────────

    async def zadd(self, name: str, mapping: dict[str, float]) -> int:
        """Add members to a sorted set with scores."""
        added = 0
        if self._available and self._redis is not None:
            try:
                added = await self._redis.zadd(name, mapping)
            except Exception as exc:
                logger.warning("Redis zadd failed, falling back: {}", exc)
        zset_key = f"_zset:{name}"
        if zset_key not in self._local_cache:
            self._local_cache[zset_key] = json.dumps({})
        current: dict[str, float] = json.loads(self._local_cache[zset_key])
        for member, score in mapping.items():
            if member not in current:
                added += 1
            current[member] = score
        self._local_cache[zset_key] = json.dumps(current)
        return added

    async def zrange(
        self,
        name: str,
        start: int = 0,
        stop: int = -1,
        desc: bool = False,
        withscores: bool = False,
    ) -> list[Any]:
        """Return members of a sorted set by index range."""
        if self._available and self._redis is not None:
            try:
                return await self._redis.zrange(name, start, stop, desc=desc, withscores=withscores)
            except Exception as exc:
                logger.warning("Redis zrange failed, falling back: {}", exc)
        zset_key = f"_zset:{name}"
        if zset_key not in self._local_cache:
            return []
        current: dict[str, float] = json.loads(self._local_cache[zset_key])
        items = sorted(current.items(), key=lambda x: x[1], reverse=desc)
        items = items[start:stop] if stop > 0 else items[start:]
        if withscores:
            return [list(item) for item in items]
        return [item[0] for item in items]

    async def zrem(self, name: str, *members: str) -> int:
        """Remove members from a sorted set."""
        removed = 0
        if self._available and self._redis is not None:
            try:
                removed = await self._redis.zrem(name, *members)
            except Exception as exc:
                logger.warning("Redis zrem failed, falling back: {}", exc)
        zset_key = f"_zset:{name}"
        if zset_key in self._local_cache:
            current: dict[str, float] = json.loads(self._local_cache[zset_key])
            for m in members:
                if m in current:
                    del current[m]
                    removed += 1
            self._local_cache[zset_key] = json.dumps(current)
        return removed


def _match_glob(pattern: str, key: str) -> bool:
    """Simple glob matching for fallback keys()."""
    import fnmatch

    return fnmatch.fnmatch(key, pattern)
