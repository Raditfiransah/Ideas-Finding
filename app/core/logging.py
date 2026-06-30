from loguru import logger
import sys
import os
from app.core.config import settings

def setup_logging():
    """Configure structured logging."""
    logger.remove()

    # Ensure logs folder exists
    os.makedirs("logs", exist_ok=True)

    # Console logging
    logger.add(
        sys.stdout,
        format=settings.LOG_FORMAT,
        level=settings.LOG_LEVEL,
        colorize=True,
    )

    # File logging with rotation
    logger.add(
        "logs/ade_{time:YYYY-MM-DD}.log",
        rotation="1 day",
        retention="30 days",
        format=settings.LOG_FORMAT,
        level="DEBUG",
    )

    # Error-only log
    logger.add(
        "logs/errors_{time:YYYY-MM-DD}.log",
        rotation="1 day",
        retention="90 days",
        level="ERROR",
        backtrace=True,
        diagnose=True,
    )

    return logger
