"""RAG retrieval node."""

from __future__ import annotations

from graph.state import GraphState, NodeContext
from tools.base import ToolContext, ToolResult


def run_rag(state: GraphState, ctx: NodeContext) -> GraphState:
    payload = {
        "classification": state.get("classification", {}),
        "metadata": state["request"].get("metadata", {}),
    }
    result: ToolResult = ctx.registry.run("incident_search", payload, ToolContext(task_id=ctx.task_id))
    findings = result.payload.get("findings", []) or [{"source": "default"}]
    state.setdefault("tool_logs", []).append(result.payload)
    state["rag_context"] = findings
    state["rag_status"] = result.payload.get("status", "NORMAL")
    return state
