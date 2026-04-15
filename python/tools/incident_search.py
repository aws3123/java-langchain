"""Incident search tool."""

from __future__ import annotations

from tools.base import Tool, ToolContext, ToolResult


class IncidentSearchTool(Tool):
    name = "incident_search"

    def run(self, payload: dict, context: ToolContext) -> ToolResult:
        classification = payload.get("classification", {})
        findings = [
            {
                "source": "knowledge_base",
                "topic": layer,
                "snippet": "历史问题摘要",
            }
            for layer in classification.get("layers", [])
        ]
        return ToolResult(name=self.name, payload={"findings": findings, "status": "NORMAL"})
