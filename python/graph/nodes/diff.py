"""Diff analysis LangGraph node."""

from __future__ import annotations

from graph.state import GraphState, NodeContext
from tools.base import ToolContext, ToolResult


def analyze_diff(state: GraphState, ctx: NodeContext) -> GraphState:
    files = state["request"].get("files", [])
    payload = {"files": files, "diffUrl": state["request"].get("diffUrl")}
    result: ToolResult = ctx.registry.run("diff_analyzer", payload, ToolContext(task_id=ctx.task_id))
    state["diff_analysis"] = result.payload
    return state
