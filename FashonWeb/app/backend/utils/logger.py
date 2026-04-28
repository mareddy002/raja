"""Structured logging utility with JSON formatting."""

import json
import logging
import sys
from datetime import datetime
from typing import Any, Optional

from pythonjsonlogger import jsonlogger


def setup_logger(
    name: str,
    level: str = "INFO",
    log_file: Optional[str] = None
) -> logging.Logger:
    """
    Configure structured logging with optional file output.

    Args:
        name: Logger name
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Optional file path for log output

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper()))

    # Create formatters
    json_formatter = jsonlogger.JsonFormatter(
        "%(timestamp)s %(level)s %(name)s %(message)s",
        timestamp=True
    )

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(json_formatter)
    logger.addHandler(console_handler)

    # File handler (optional)
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(json_formatter)
        logger.addHandler(file_handler)

    return logger


class ContextualLogger:
    """Logger with request context (request ID, user, etc.)."""

    def __init__(self, logger: logging.Logger, context: Optional[dict] = None):
        self.logger = logger
        self.context = context or {}

    def _add_context(self, extra: Optional[dict] = None) -> dict:
        """Merge context into log extra data."""
        log_data = {"context": self.context.copy()}
        if extra:
            log_data.update(extra)
        return log_data

    def info(self, msg: str, **kwargs) -> None:
        """Log info level with context."""
        self.logger.info(msg, extra=self._add_context(kwargs))

    def error(self, msg: str, **kwargs) -> None:
        """Log error level with context."""
        self.logger.error(msg, extra=self._add_context(kwargs))

    def warning(self, msg: str, **kwargs) -> None:
        """Log warning level with context."""
        self.logger.warning(msg, extra=self._add_context(kwargs))

    def debug(self, msg: str, **kwargs) -> None:
        """Log debug level with context."""
        self.logger.debug(msg, extra=self._add_context(kwargs))


# Create module-level logger
logger = setup_logger("fashion_api")
