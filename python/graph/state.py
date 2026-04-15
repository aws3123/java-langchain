"""Shared state definition for the AI review LangGraph."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, TypedDict

from services.task_service import TaskService
from telemetry.hooks import TelemetryHook
from tools.registry import ToolRegistry


class GraphState(TypedDict, total=False):
    task_id: str
    request: Dict[str, Any]
    diff_analysis: Dict[str, Any]
    classification: Dict[str, Any]
    rule_findings: List[Dict[str, Any]]
    rag_context: List[Dict[str, Any]]
    rag_status: str
    tool_logs: List[Dict[str, Any]]
    risk_score: float
    breakdown: List[Dict[str, Any]]
    need_human_review: bool
    summary: str
    recommendations: List[Dict[str, Any]]


@dataclass(slots=True)
class NodeContext:
    task_id: str
    registry: ToolRegistry
    task_service: TaskService | None = None
    telemetry: TelemetryHook | None = None
