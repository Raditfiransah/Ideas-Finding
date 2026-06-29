"""
Core configuration, dependencies, and shared infrastructure.

Export conventions
------------------
* ``settings`` — :class:`app.core.config.Settings` singleton
* ``logger`` — preconfigured :func:`loguru.logger` instance
* ``get_db`` — async SQLAlchemy session factory
* ``get_redis`` — async Redis client factory
* ``ADEError`` — base exception (and all sub-classes)
"""

from app.core.config import settings
from app.core.deps import get_db, get_redis, get_settings
from app.core.exceptions import (
    ADEError,
    AgentError,
    ConfigurationError,
    IdeaNotFoundError,
    LLMTimeoutError,
    SessionAlreadyRunningError,
    SessionNotFoundError,
)
from app.core.logging import logger
from app.core.security import APIKeyMiddleware, validate_api_key

__all__ = [
    # config
    "settings",
    # logging
    "logger",
    # deps
    "get_db",
    "get_redis",
    "get_settings",
    # exceptions
    "ADEError",
    "LLMTimeoutError",
    "AgentError",
    "SessionNotFoundError",
    "SessionAlreadyRunningError",
    "IdeaNotFoundError",
    "ConfigurationError",
    # security
    "validate_api_key",
    "APIKeyMiddleware",
]
