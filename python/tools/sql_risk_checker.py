"""SQL risk checker tool."""

from __future__ import annotations

from tools.base import Tool, ToolContext, ToolResult


class SQLRiskCheckerTool(Tool):
    name = "sql_risk_checker"

    def run(self, payload: dict, context: ToolContext) -> ToolResult:
        findings = []
        for file in payload.get("files", []):
            if "DELETE" in file.get("diff", ""):
                findings.append(
                    {
                        "severity": "HIGH",
                        "detail": f"Potential destructive query in {file.get('path')}",
                        "taskId": context.task_id,
                    }
                )
        return ToolResult(name=self.name, payload={"findings": findings})
