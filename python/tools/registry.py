"""Registry for tool lookup and invocation with stub implementations."""

from __future__ import annotations

from typing import Dict

from tools.base import Tool, ToolContext, ToolResult
from tools.diff_analyzer import DiffAnalyzerTool
from tools.sql_risk_checker import SQLRiskCheckerTool
from tools.api_breaking_checker import APIBreakingCheckerTool
from tools.incident_search import IncidentSearchTool
from tools.test_coverage_checker import TestCoverageCheckerTool
from tools.config_change_checker import ConfigChangeCheckerTool


class ToolRegistry:
    def __init__(self) -> None:
        self._registry: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._registry[tool.name] = tool

    def run(self, name: str, payload: dict, context: ToolContext) -> ToolResult:
        if name not in self._registry:
            raise KeyError(f"Tool '{name}' not registered")
        return self._registry[name].run(payload, context)


def build_default_registry() -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(DiffAnalyzerTool())
    registry.register(SQLRiskCheckerTool())
    registry.register(APIBreakingCheckerTool())
    registry.register(IncidentSearchTool())
    registry.register(TestCoverageCheckerTool())
    registry.register(ConfigChangeCheckerTool())
    return registry
