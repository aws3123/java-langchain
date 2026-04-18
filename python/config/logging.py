"""Logging configuration helpers for the FastAPI service."""

from __future__ import annotations

import logging
import sys

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s trace=%(trace_id)s task=%(task_id)s %(message)s"


def configure_logging() -> None:
    """Configure root logger with a JSON-friendly stream handler."""

    handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter(LOG_FORMAT)
    handler.setFormatter(formatter)

    root = logging.getLogger()
    if not root.handlers:
        root.addHandler(handler)
    root.setLevel(logging.INFO)
