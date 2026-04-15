"""Incident search tool."""

from __future__ import annotations

from config.settings import AppSettings
from repositories.db import search_incidents_pgvector
from tools.base import Tool, ToolContext, ToolResult


class IncidentSearchTool(Tool):
    name = "incident_search"

    def run(self, payload: dict, context: ToolContext) -> ToolResult:
        settings = AppSettings()
        classification = payload.get("classification", {})

        if settings.vector_backend != "pgvector":
            findings = [
                {
                    "source": "knowledge_base",
                    "topic": layer,
                    "snippet": "历史问题摘要",
                }
                for layer in classification.get("layers", [])
            ]
            return ToolResult(name=self.name, payload={"findings": findings, "status": "NORMAL"})

        try:
            query = " ".join(classification.get("layers", []) or ["general"])
            rows = search_incidents_pgvector(query, settings.pgvector_top_k, settings=settings)
            findings = [
                {
                    "source": "pgvector",
                    "topic": row.get("title", "unknown"),
                    "snippet": row.get("snippet", ""),
                    "score": row.get("score", 0),
                }
                for row in rows
            ]
            return ToolResult(name=self.name, payload={"findings": findings, "status": "NORMAL"})
        except Exception:
            return ToolResult(name=self.name, payload={"findings": [], "status": "DEGRADED"})
