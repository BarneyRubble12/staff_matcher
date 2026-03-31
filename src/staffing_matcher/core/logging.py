"""Structured logging configuration for Staffing Matcher."""

from __future__ import annotations

import structlog
from structlog.types import FilteringBoundLogger

from staffing_matcher.core.settings import Settings


def configure_logging(settings: Settings) -> None:
    """
    Configure structlog for the application.

    In local mode: uses ConsoleRenderer with colours and timestamp.
    In production mode: uses JSONRenderer with ISO 8601 timestamps.

    Args:
        settings: Application settings containing env configuration
    """
    processors = [
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    if settings.env == "production":
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer(colors=True))

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.WriteLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> FilteringBoundLogger:
    """
    Return a bound logger for the given module name.

    Args:
        name: Module name (typically __name__)

    Returns:
        Bound logger instance
    """
    return structlog.get_logger(name)
