"""Risk scoring node."""

from __future__ import annotations

from graph.state import GraphState, NodeContext


def score_risks(state: GraphState, ctx: NodeContext) -> GraphState:
    rule_findings = state.get("rule_findings", [])
    rag_context = state.get("rag_context", [])
    coverage = state.get("classification", {}).get("summary", {}).get("coverage", 1.0)
    score = 0.2
    score += min(len([f for f in rule_findings if f.get("severity") == "HIGH"]) * 0.2, 0.5)
    score += min(len(rag_context) * 0.1, 0.3)
    score += 0.2 if coverage < 0.8 else 0
    score = min(score, 1.0)
    state["risk_score"] = score
    state["breakdown"] = [
        {"dimension": "rules", "score": min(score, 1.0), "count": len(rule_findings)},
        {"dimension": "rag", "score": min(len(rag_context) * 0.1, 1), "count": len(rag_context)},
        {"dimension": "tests", "score": 1 - coverage},
    ]
    state["need_human_review"] = score >= 0.7
    return state
