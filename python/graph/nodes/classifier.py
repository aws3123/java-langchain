"""Change classification node."""

from __future__ import annotations

from graph.state import GraphState, NodeContext
from tools.base import ToolContext, ToolResult


def classify_changes(state: GraphState, ctx: NodeContext) -> GraphState:
    diff_meta = state.get("diff_analysis", {})
    payload = diff_meta or {"files": state["request"].get("files", [])}
    result: ToolResult = ctx.registry.run("test_coverage_checker", payload, ToolContext(task_id=ctx.task_id))
    files = payload.get("files", [])
    layers = []
    for file_meta in files:
        path = file_meta.get("path", "")
        if "controller" in path:
            layers.append("controller")
        elif "service" in path:
            layers.append("service")
        elif "sql" in path:
            layers.append("sql")
        else:
            layers.append("other")
    state["classification"] = {
        "layers": layers or ["other"],
        "summary": result.payload,
    }
    return state
