"""Rule checking node aggregating tool results."""

from __future__ import annotations

from graph.state import GraphState, NodeContext
from tools.base import ToolContext, ToolResult

RULE_TOOLS = [
    "sql_risk_checker",
    "api_breaking_checker",
    "config_change_checker",
]


def run_rule_checks(state: GraphState, ctx: NodeContext) -> GraphState:
    findings: list[dict] = []
    payload = state.get("diff_analysis", {})
    context = ToolContext(task_id=ctx.task_id)
    for tool in RULE_TOOLS:
        result: ToolResult = ctx.registry.run(tool, payload, context)
        tool_findings = result.payload.get("findings", []) or [
            {"severity": "INFO", "detail": "No findings"}
        ]
        findings.extend({**item, "tool": tool} for item in tool_findings)
    state["rule_findings"] = findings
    return state
