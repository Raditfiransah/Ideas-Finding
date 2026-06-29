"""
Custom exception hierarchy for the ADE application.

All domain exceptions inherit from :class:`ADEError`, which is automatically
caught by the FastAPI exception handler registered below.
"""

from datetime import datetime, timezone
from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse
from loguru import logger


# ── Base ───────────────────────────────────────────────────────────────────


class ADEError(Exception):
    """Base exception for all ADE-domain errors."""

    code: str = "ADE_ERROR"
    http_status: int = 500
    message: str = "An unexpected error occurred."

    def __init__(self, message: str | None = None, *, detail: Any = None) -> None:
        if message is not None:
            self.message = message
        self.detail = detail
        super().__init__(self.message)


# ── Domain exceptions ─────────────────────────────────────────────────────


class LLMTimeoutError(ADEError):
    """Raised when an LLM provider fails to respond within the configured timeout."""

    code: str = "LLM_TIMEOUT"
    http_status: int = 504
    message: str = "The LLM provider did not respond in time."


class AgentError(ADEError):
    """Raised when an individual deliberation agent encounters a failure."""

    code: str = "AGENT_ERROR"
    http_status: int = 500
    message: str = "A deliberation agent encountered an error."


class SessionNotFoundError(ADEError):
    """Raised when the requested deliberation session does not exist."""

    code: str = "SESSION_NOT_FOUND"
    http_status: int = 404
    message: str = "The requested deliberation session was not found."


class SessionAlreadyRunningError(ADEError):
    """Raised when an attempt is made to start a session that is already active."""

    code: str = "SESSION_ALREADY_RUNNING"
    http_status: int = 409
    message: str = "The deliberation session is already running."


class IdeaNotFoundError(ADEError):
    """Raised when a specific idea is not found within a session."""

    code: str = "IDEA_NOT_FOUND"
    http_status: int = 404
    message: str = "The requested idea was not found."


class ConfigurationError(ADEError):
    """Raised when the application or a provider is misconfigured."""

    code: str = "CONFIGURATION_ERROR"
    http_status: int = 500
    message: str = "The application is misconfigured."


class RateLimitError(ADEError):
    """Raised when a client exceeds the configured rate limit."""

    code: str = "RATE_LIMITED"
    http_status: int = 429
    message: str = "Rate limit exceeded"

    def __init__(
        self,
        retry_after: int = 60,
        message: str | None = None,
        *,
        detail: Any = None,
    ) -> None:
        self.retry_after = retry_after
        super().__init__(message, detail=detail)


class UnauthorizedError(ADEError):
    """Raised when authentication fails."""

    code: str = "UNAUTHORIZED"
    http_status: int = 401
    message: str = "Invalid or missing API key"


class ForbiddenError(ADEError):
    """Raised when the client lacks sufficient permissions."""

    code: str = "FORBIDDEN"
    http_status: int = 403
    message: str = "Insufficient permissions"


# ── FastAPI exception handler ─────────────────────────────────────────────


def ade_error_handler(request: Request, exc: ADEError) -> JSONResponse:
    """FastAPI exception handler that serialises ``ADEError`` subclasses into a
    consistent JSON envelope.

    Response body structure::

        {
            "error": {
                "code": "SESSION_NOT_FOUND",
                "message": "The requested deliberation session was not found.",
                "timestamp": "2026-06-29T02:30:00.123456+00:00",
                "path": "/api/v1/sessions/abc-123"
            }
        }
    """
    logger.opt(exception=exc).warning(
        "ADEError caught: code=%s status=%s path=%s detail=%s",
        exc.code,
        exc.http_status,
        request.url.path,
        exc.detail,
    )

    return JSONResponse(
        status_code=exc.http_status,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "path": request.url.path,
            }
        },
    )
