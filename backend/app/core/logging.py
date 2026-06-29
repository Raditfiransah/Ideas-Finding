"""
Logging configuration backed by Loguru.

Call ``setup_logging()`` once during application startup to replace the
default logger with structured, rotating handlers.
"""

import sys

from loguru import logger as _logger

from app.core.config import settings


def setup_logging():
    """Configure Loguru sinks for console and file rotation.

    *Console* — respects ``settings.LOG_LEVEL`` with colourised output.
    *Rotating file ``logs/ade_*.log``* — DEBUG level, kept 30 days.
    *Rotating file ``logs/errors_*.log``* — ERROR level with full
    backtrace, kept 90 days.

    Returns the configured root logger instance.
    """
    _logger.remove()

    # Stdout sink
    _logger.add(
        sys.stdout,
        format=(
            "{time:YYYY-MM-DD HH:mm:ss} | {level:<7} | "
            "{name}:{function}:{line} | {message}"
        ),
        level=settings.LOG_LEVEL,
        colorize=True,
    )

    # Rotating DEBUG log
    _logger.add(
        "logs/ade_{time:YYYY-MM-DD}.log",
        rotation="1 day",
        retention="30 days",
        level="DEBUG",
    )

    # Rotating ERROR log with full trace
    _logger.add(
        "logs/errors_{time:YYYY-MM-DD}.log",
        rotation="1 day",
        retention="90 days",
        level="ERROR",
        backtrace=True,
        diagnose=True,
    )

    return _logger


logger = setup_logging()
"""Preconfigured module-level logger for import convenience."""
