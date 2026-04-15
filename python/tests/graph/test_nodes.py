"""Unit tests for graph nodes."""

from __future__ import annotations

from unittest.mock import Mock

from graph.nodes import diff, classifier, rules, rag, scoring, report
from graph.state import GraphState, NodeContext
from tools.base import ToolContext, ToolResult


def make_state() -> GraphState:
    return {
        "task_id": "task-1",
        "request": {"files": [{"path": "app/controller.py", "diff": ""}]},
    }


def make_context(mock_registry=None) -> NodeContext:
    registry = mock_registry or Mock()
    registry.run.return_value = ToolResult(name="tool", payload={"findings": []})
    return NodeContext(task_id="task-1", registry=registry)


def test_diff_node_stores_analysis():
    state = make_state()
    registry = Mock()
    registry.run.return_value = ToolResult(name="diff", payload={"files": state["request"]["files"], "summary": {"total_files": 1}})
    ctx = make_context(registry)
    diff.analyze_diff(state, ctx)
    assert "diff_analysis" in state
    registry.run.assert_called_once()


def test_classifier_layers_generated():
    state = make_state()
    registry = Mock()
    registry.run.return_value = ToolResult(name="coverage", payload={"coverage": 0.5})
    ctx = make_context(registry)
    classifier.classify_changes(state, ctx)
    assert state["classification"]["layers"] == ["controller"]


def test_rules_node_accumulates_findings():
    state = {"diff_analysis": {"files": []}, "request": {}}
    registry = Mock()
    registry.run.return_value = ToolResult(name="checker", payload={"findings": [{"severity": "HIGH"}]})
    registry.run.return_value.payload["findings"] = [{"severity": "HIGH"}]
    ctx = make_context(registry)
    rules.run_rule_checks(state, ctx)
    assert state["rule_findings"][0]["tool"]


def test_rag_node_sets_status():
    state = {"classification": {"layers": ["controller"]}, "request": {"metadata": {}}}
    registry = Mock()
    registry.run.return_value = ToolResult(name="rag", payload={"findings": [{"source": "kb"}], "status": "NORMAL"})
    ctx = make_context(registry)
    rag.run_rag(state, ctx)
    assert state["rag_context"] and state["rag_status"] == "NORMAL"


def test_scoring_sets_breakdown():
    state = {
        "rule_findings": [{"severity": "HIGH"}],
        "rag_context": [{"source": "kb"}],
        "classification": {"summary": {"coverage": 0.5}},
    }
    ctx = make_context()
    scoring.score_risks(state, ctx)
    assert state["risk_score"] >= 0.2
    assert len(state["breakdown"]) == 3


def test_report_generates_recommendations():
    state = {
        "risk_score": 0.7,
        "classification": {"layers": ["controller"], "summary": {"coverage": 0.6}},
        "rule_findings": [{}],
    }
    ctx = make_context()
    report.summarize(state, ctx)
    assert state["summary"].startswith("整体风险")
    assert len(state["recommendations"]) == 2
