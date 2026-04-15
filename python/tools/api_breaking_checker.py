"""API breaking change checker tool."""

from __future__ import annotations

from tools.base import Tool, ToolContext, ToolResult


class APIBreakingCheckerTool(Tool):
    name = "api_breaking_checker"

    def run(self, payload: dict, context: ToolContext) -> ToolResult:
        findings = []
        for file in payload.get("files", []):
            if "@Deprecated" in file.get("diff", ""):
                findings.append(
                    {
                        "severity": "MEDIUM",
                        "detail": f"Deprecated API usage in {file.get('path')}",
                        "taskId": context.task_id,
                    }
                )
        return ToolResult(name=self.name, payload={"findings": findings})
