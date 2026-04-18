"""Test coverage checker tool."""

from __future__ import annotations

from tools.base import Tool, ToolContext, ToolResult


class TestCoverageCheckerTool(Tool):
    name = "test_coverage_checker"

    def run(self, payload: dict, context: ToolContext) -> ToolResult:
        coverage = payload.get("coverage", 0.0)
        findings = []
        if coverage < 0.8:
            findings.append(
                {
                    "severity": "LOW",
                    "detail": f"Coverage below target: {coverage:.0%}",
                    "taskId": context.task_id,
                }
            )
        return ToolResult(name=self.name, payload={"findings": findings, "coverage": coverage})
