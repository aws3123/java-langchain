"""Utility helpers for the FastAPI application."""

from __future__ import annotations

import uuid


def create_trace_id() -> str:
    return uuid.uuid4().hex
