"""Configuration change checker."""

from __future__ import annotations

from tools.base import Tool, ToolContext, ToolResult


class ConfigChangeCheckerTool(Tool):
    name = "config_change_checker"

    def run(self, payload: dict, context: ToolContext) -> ToolResult:
        findings = []
        for file in payload.get("files", []):
            if file.get("path", "").endswith(".yml"):
                findings.append(
                    {
                        "severity": "MEDIUM",
                        "detail": f"Config modified: {file.get('path')}",
                        "taskId": context.task_id,
                    }
                )
        return ToolResult(name=self.name, payload={"findings": findings})
