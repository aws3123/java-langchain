"""Stage C incident_search tests for pgvector and degraded fallback."""

from __future__ import annotations

from config.settings import AppSettings
from tools.base import ToolContext
from tools.incident_search import IncidentSearchTool


def test_incident_search_uses_pgvector_rows(monkeypatch):
    monkeypatch.setattr("tools.incident_search.AppSettings", lambda: AppSettings(vector_backend="pgvector", pgvector_top_k=2))
    captured = {}

    def _fake_search(query, top_k, settings=None):
        captured["query"] = query
        captured["top_k"] = top_k
        return [
            {"title": "incident-a", "snippet": "A", "score": 0.9},
            {"title": "incident-b", "snippet": "B", "score": 0.8},
        ]

    monkeypatch.setattr("tools.incident_search.search_incidents_pgvector", _fake_search)

    tool = IncidentSearchTool()
    result = tool.run({"classification": {"layers": ["service"]}}, ToolContext(task_id="t1"))

    assert captured["query"] == "service"
    assert captured["top_k"] == 2
    assert result.payload["status"] == "NORMAL"
    assert len(result.payload["findings"]) == 2
    assert result.payload["findings"][0]["source"] == "pgvector"
    assert result.payload["findings"][0]["score"] == 0.9


def test_incident_search_returns_degraded_on_error(monkeypatch):
    monkeypatch.setattr("tools.incident_search.AppSettings", lambda: AppSettings(vector_backend="pgvector", pgvector_top_k=2))

    def raise_error(*args, **kwargs):
        raise RuntimeError("db down")

    monkeypatch.setattr("tools.incident_search.search_incidents_pgvector", raise_error)

    tool = IncidentSearchTool()
    result = tool.run({"classification": {"layers": ["service"]}}, ToolContext(task_id="t1"))

    assert result.payload["status"] == "DEGRADED"
    assert result.payload["findings"] == []
