"""Manages persistence of review results and report references."""

from __future__ import annotations

from repositories.base import ResultRepositoryProtocol
from schemas.enums import TaskStatus
from schemas.result import Recommendation, ReviewResult, RiskBreakdown


class ResultService:
    def __init__(self, repository: ResultRepositoryProtocol) -> None:
        self._repo = repository

    def build_default_result(self, task_id: str) -> ReviewResult:
        return ReviewResult(
            taskId=task_id,
            status=TaskStatus.SUCCEEDED,
            riskScore=50,
            riskBreakdown=[
                RiskBreakdown(dimension="style", score=10),
                RiskBreakdown(dimension="bug", score=30),
            ],
            recommendations=[
                Recommendation(title="保持现有测试覆盖率", detail="继续维护单测"),
                Recommendation(title="增加集成测试", detail="覆盖核心链路"),
            ],
            reportUrl=f"https://reports.local/{task_id}.json",
            needHumanReview=False,
            ragStatus="NORMAL",
            tier="LLM_ENHANCED",
            traceId=f"trace-{task_id}",
            mode="SYNC",
        )

    def save(self, result: ReviewResult) -> ReviewResult:
        return self._repo.save(result)

    def get(self, task_id: str) -> ReviewResult | None:
        return self._repo.get(task_id)
