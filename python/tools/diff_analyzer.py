"""Diff analyzer tool implementation."""

from __future__ import annotations

from tools.base import Tool, ToolContext, ToolResult


class DiffAnalyzerTool(Tool):
    name = "diff_analyzer"

    def run(self, payload: dict, context: ToolContext | None = None) -> ToolResult:
        files = payload.get("files", [])
        summary = {"total_files": len(files), "paths": [f.get("path") for f in files]}
        return ToolResult(name=self.name, payload={"files": files, "summary": summary})
