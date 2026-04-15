"""Reporting node synthesizing summary and recommendations."""

from __future__ import annotations

from graph.state import GraphState, NodeContext


def summarize(state: GraphState, ctx: NodeContext) -> GraphState:
    risk = int(round((state.get("risk_score") or 0.5) * 100))
    layers = state.get("classification", {}).get("layers", [])
    state["summary"] = f"整体风险 {risk}/100，涉及层级: {', '.join(layers)}"
    state["recommendations"] = [
        {
            "title": "提升覆盖率",
            "detail": f"当前覆盖率 {state.get('classification', {}).get('summary', {}).get('coverage', 1):.0%}",
        },
        {
            "title": "关注规则命中",
            "detail": f"发现 {len(state.get('rule_findings', []))} 项规则告警",
        },
    ]
    return state
