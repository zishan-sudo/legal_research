"""Structured logging setup using structlog."""

import logging
import sys
from pathlib import Path

import structlog

from .config import get_config

_CONFIGURED = False


def setup_logging() -> None:
    """Configure structlog with JSON or console rendering."""
    global _CONFIGURED
    if _CONFIGURED:
        return

    config = get_config()
    log_level = getattr(logging, config.log_level.upper(), logging.INFO)

    # Ensure log directory exists
    log_dir = Path(config.log_output_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    # Configure standard logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )

    # Structlog processors
    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
    ]

    if config.log_format == "json":
        renderer: structlog.types.Processor = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer(colors=True)

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.processors.format_exc_info,
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )

    _CONFIGURED = True


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Get a named logger instance."""
    setup_logging()
    return structlog.get_logger(name)
