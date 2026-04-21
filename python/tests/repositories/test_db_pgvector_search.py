"""pgvector semantic search repository tests."""

from __future__ import annotations

from config.settings import AppSettings
from repositories import db as db_module


class _FakeResult:
    def mappings(self):
        return self

    def all(self):
        return [{"title": "incident-a", "snippet": "A", "score": 0.91}]


class _FakeConnection:
    def __init__(self, sink: dict):
        self.sink = sink

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, sql, params):
        self.sink["sql"] = str(sql)
        self.sink["params"] = params
        return _FakeResult()


class _FakeEngine:
    def __init__(self, sink: dict):
        self.sink = sink

    def connect(self):
        return _FakeConnection(self.sink)


def test_search_incidents_pgvector_uses_embedding_distance(monkeypatch):
    settings = AppSettings(
        vector_backend="pgvector",
        pgvector_table="incident_vectors",
        pgvector_top_k=3,
        llm_api_base="https://example.com/v1",
        llm_api_key="k",
        embedding_model="text-embedding-3-small",
        embedding_timeout_seconds=5,
    )
    sink: dict = {}

    monkeypatch.setattr(db_module, "_fetch_query_embedding", lambda query, settings: [0.1, 0.2, 0.3])
    monkeypatch.setattr(db_module, "get_pgvector_engine", lambda settings=None: _FakeEngine(sink))

    rows = db_module.search_incidents_pgvector("service cache", top_k=3, settings=settings)

    assert len(rows) == 1
    assert rows[0]["title"] == "incident-a"
    assert "embedding <=> CAST(:query_vector AS vector)" in sink["sql"]
    assert sink["params"]["top_k"] == 3
    assert sink["params"]["query_vector"] == "[0.1,0.2,0.3]"
