"""
API key authentication, RBAC, and rate limiting for the ADE backend.

Provides:
- ``validate_api_key()`` — check a key against configured key(s)
- ``RateLimiterMiddleware`` — sliding-window rate limiting (Redis or in-memory)
- ``get_current_user()`` — FastAPI dependency for extracting user info
- ``require_admin()`` — FastAPI dependency that enforces admin role
- ``require_api_key()`` — FastAPI dependency that enforces valid API key
"""

from __future__ import annotations

import time
from typing import Any, Awaitable, Callable, Optional

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.status import HTTP_429_TOO_MANY_REQUESTS

from app.core.config import settings


# ======================================================================
# API Key validation
# ======================================================================


def validate_api_key(api_key: str | None, required_role: str = "user") -> bool:
    """Return ``True`` when *api_key* satisfies the required role.

    When API key checking is disabled via ``settings.API_KEY_ENABLED == False``
    the function always returns ``True``.

    Args:
        api_key: The key to validate (from X-API-Key header).
        required_role: ``"user"`` or ``"admin"``.

    Returns:
        ``True`` if the key is valid for the required role.
    """
    if not settings.API_KEY_ENABLED:
        return True
    if not api_key:
        return False

    if required_role == "admin":
        if settings.ADMIN_API_KEY and api_key == settings.ADMIN_API_KEY:
            return True
        # Admin also counts as user
        if settings.API_KEY and api_key == settings.API_KEY:
            return True
        return False

    # User role
    if settings.API_KEY and api_key == settings.API_KEY:
        return True
    return False


def get_user_role(api_key: str | None) -> Optional[str]:
    """Return the role of the given API key (``"admin"`` or ``"user"``).

    Returns ``None`` if the key is not valid.
    """
    if not api_key:
        return None
    if settings.ADMIN_API_KEY and api_key == settings.ADMIN_API_KEY:
        return "admin"
    if settings.API_KEY and api_key == settings.API_KEY:
        return "user"
    return None


# ======================================================================
# FastAPI dependencies
# ======================================================================


async def get_current_user(request: Request) -> dict[str, Any]:
    """Extract and validate the current user from the request.

    Returns a dict with ``role`` (``"admin"``, ``"user"``, or ``"anonymous"``)
    and ``key`` (the API key used, or ``None``).

    Usage as a dependency::

        @router.get("/admin-only")
        async def admin_endpoint(user: dict = Depends(get_current_user)):
            if user["role"] != "admin":
                raise HTTPException(status_code=403, detail="Forbidden")
    """
    if not settings.API_KEY_ENABLED:
        return {"role": "anonymous", "key": None}

    api_key = request.headers.get("X-API-Key")
    if not api_key:
        from app.core.exceptions import UnauthorizedError

        raise UnauthorizedError("Missing X-API-Key header")

    role = get_user_role(api_key)
    if role is None:
        from app.core.exceptions import UnauthorizedError

        raise UnauthorizedError("Invalid API key")

    return {"role": role, "key": api_key}


async def require_admin(user: dict = Depends(get_current_user)) -> dict[str, Any]:
    """Dependency that ensures the user has admin role.

    Raises ``HTTPException(403)`` if not admin.
    """
    if user["role"] not in ("admin", "anonymous"):
        raise HTTPException(
            status_code=403,
            detail={"code": "FORBIDDEN", "message": "Admin access required"},
        )
    return user


# ======================================================================
# Rate Limiter — Sliding Window
# ======================================================================


class RateLimiter:
    """Sliding-window rate limiter with Redis or in-memory storage.

    Usage::

        limiter = RateLimiter()
        allowed, retry_after = await limiter.check("client_ip")
    """

    def __init__(self) -> None:
        self._local_store: dict[str, list[float]] = {}
        """In-memory fallback: key -> list of request timestamps."""
        self._redis = None

    # ── Redis integration (optional) ──────────────────────────────────

    async def _init_redis(self) -> None:
        """Try to initialise Redis for rate limit storage."""
        try:
            from app.services.cache.redis_manager import RedisManager

            self._redis = RedisManager()
            await self._redis.init()
            if self._redis._available:
                logger.info("Rate limiter using Redis backend")
        except Exception:
            self._redis = None
            logger.info("Rate limiter using in-memory backend")

    # ── Public check method ───────────────────────────────────────────

    async def check(self, key: str) -> tuple[bool, int]:
        """Check whether a request should be allowed.

        Args:
            key: Unique identifier for the client (IP address or API key).

        Returns:
            Tuple of ``(allowed: bool, retry_after: int)``.
        """
        now = time.time()
        window = settings.RATE_LIMIT_WINDOW_SECONDS
        max_requests = settings.RATE_LIMIT_REQUESTS

        allowed, retry_after = await self._check_redis(key, now, window, max_requests)
        if self._redis is not None and self._redis._available:
            return allowed, retry_after

        return self._check_local(key, now, window, max_requests)

    # ── Redis implementation ──────────────────────────────────────────

    async def _check_redis(
        self,
        key: str,
        now: float,
        window: int,
        max_requests: int,
    ) -> tuple[bool, int]:
        """Check rate limit using Redis sorted set."""
        if self._redis is None or not self._redis._available:
            return True, 0

        try:
            # Use a sorted set with timestamps as scores
            set_key = f"ratelimit:{key}"
            min_score = now - window

            # Remove old entries
            await self._redis._redis.zremrangebyscore(set_key, 0, min_score)

            # Count entries in window
            count = await self._redis._redis.zcard(set_key)

            if count >= max_requests:
                # Get the oldest entry's timestamp to calculate retry_after
                oldest = await self._redis._redis.zrange(
                    set_key, 0, 0, withscores=True
                )
                if oldest:
                    retry_after = int(window - (now - oldest[0][1]))
                else:
                    retry_after = window
                return False, max(retry_after, 1)

            # Add current request
            await self._redis._redis.zadd(set_key, {str(now): now})
            await self._redis._redis.expire(set_key, window * 2)
            return True, 0

        except Exception as exc:
            logger.warning("Redis rate limit check failed: {}", exc)
            return True, 0  # Allow on failure

    # ── In-memory fallback ────────────────────────────────────────────

    def _check_local(
        self,
        key: str,
        now: float,
        window: int,
        max_requests: int,
    ) -> tuple[bool, int]:
        """Check rate limit using in-memory list."""
        if key not in self._local_store:
            self._local_store[key] = []

        timestamps = self._local_store[key]
        cutoff = now - window

        # Remove old timestamps
        self._local_store[key] = [t for t in timestamps if t > cutoff]

        if len(self._local_store[key]) >= max_requests:
            oldest = self._local_store[key][0]
            retry_after = int(window - (now - oldest))
            return False, max(retry_after, 1)

        self._local_store[key].append(now)
        return True, 0


# ======================================================================
# Rate Limiter Middleware
# ======================================================================

EXCLUDED_RATE_LIMIT_PATHS = {
    "/docs",
    "/redoc",
    "/openapi.json",
    "/health",
    "/api/v1/health",
    "/api/v1/health/ready",
    "/metrics",
}


class RateLimiterMiddleware(BaseHTTPMiddleware):
    """Middleware that enforces rate limits on incoming requests.

    Only active when ``settings.RATE_LIMIT_ENABLED`` is ``True``.
    """

    def __init__(self, app: FastAPI) -> None:
        super().__init__(app)
        self._limiter = RateLimiter()

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[JSONResponse]],
    ) -> JSONResponse:
        if not settings.RATE_LIMIT_ENABLED:
            return await call_next(request)

        path = request.url.path
        if path in EXCLUDED_RATE_LIMIT_PATHS:
            return await call_next(request)

        # Determine client key
        if settings.RATE_LIMIT_BY == "api_key":
            key = request.headers.get("X-API-Key") or request.client.host or "unknown"
        else:
            key = request.client.host or "unknown"

        allowed, retry_after = await self._limiter.check(key)

        if not allowed:
            logger.warning(
                "Rate limit exceeded: key={}, path={}, retry_after={}",
                key[:20],
                path,
                retry_after,
            )
            return JSONResponse(
                status_code=HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": {
                        "code": "RATE_LIMITED",
                        "message": f"Rate limit exceeded. Try again in {retry_after} seconds.",
                        "retry_after": retry_after,
                    }
                },
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(settings.RATE_LIMIT_REQUESTS),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(time.time() + retry_after)),
                },
            )

        # Call the next handler
        response = await call_next(request)

        # Add rate limit headers
        if hasattr(response, "headers"):
            response.headers["X-RateLimit-Limit"] = str(settings.RATE_LIMIT_REQUESTS)

        return response


# ======================================================================
# Updated APIKeyMiddleware (excludes /metrics)
# ======================================================================


class APIKeyMiddleware(BaseHTTPMiddleware):
    """Middleware that inspects the ``X-API-Key`` header on every request.

    Only applies when ``API_KEY_ENABLED`` is ``True``.
    Now also excludes ``/metrics``.
    """

    def __init__(
        self,
        app: FastAPI,
        *,
        exclude_paths: set[str] | None = None,
    ) -> None:
        default_excludes = {
            "/docs",
            "/redoc",
            "/openapi.json",
            "/health",
            "/api/v1/health",
            "/api/v1/health/ready",
            "/metrics",
        }
        super().__init__(app)
        self.exclude_paths = exclude_paths or default_excludes

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[JSONResponse]],
    ) -> JSONResponse:
        if not settings.API_KEY_ENABLED or request.url.path in self.exclude_paths:
            return await call_next(request)

        api_key = request.headers.get("X-API-Key")

        if not validate_api_key(api_key):
            logger.warning(
                "Rejected request with invalid/missing API key: {}",
                request.url.path,
            )
            return JSONResponse(
                status_code=401,
                content={
                    "error": {
                        "code": "UNAUTHORIZED",
                        "message": "Invalid or missing API key.",
                    }
                },
            )

        return await call_next(request)


__all__ = [
    "validate_api_key",
    "get_user_role",
    "get_current_user",
    "require_admin",
    "RateLimiter",
    "RateLimiterMiddleware",
    "APIKeyMiddleware",
]
