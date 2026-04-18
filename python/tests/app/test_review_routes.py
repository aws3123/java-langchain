from fastapi.testclient import TestClient

from app.main import app
from app.dependencies import get_task_service
from schemas.enums import TaskStatus

client = TestClient(app)


def make_payload() -> dict:
    return {
        "projectId": "p1",
        "repo": "repo",
        "branch": "main",
        "files": [{"path": "a.py", "diff": "+1"}],
        "mode": "SYNC",
        "riskPreferences": {},
        "metadata": {},
    }


def test_sync_review_returns_expected_fields() -> None:
    response = client.post("/ai/review/sync", json=make_payload())
    assert response.status_code == 200
    body = response.json()
    assert "taskId" in body
    assert "riskScore" in body
    assert "riskBreakdown" in body
    assert "recommendations" in body
    assert "reportUrl" in body

    logs_resp = client.get(f"/ai/review/logs/{body['taskId']}")
    assert logs_resp.status_code == 200
    logs = logs_resp.json()
    assert len(logs) == 6
    assert [item["node"] for item in logs] == [
        "diff",
        "classifier",
        "rules",
        "rag",
        "scoring",
        "report",
    ]


def test_async_then_status_retrieval() -> None:
    enqueue = client.post("/ai/review/async", json=make_payload())
    assert enqueue.status_code == 200
    enqueue_body = enqueue.json()
    assert enqueue_body["status"] == "QUEUED"
    task_id = enqueue_body["taskId"]

    # simulate worker processing via sync run to reuse logic
    from services.ai_service import AIService
    from app.dependencies import get_ai_service

    from schemas.request import ReviewRequest

    ai_service: AIService = get_ai_service()
    ai_service.process_task(task_id, ReviewRequest(**make_payload(), taskId=task_id))

    status = client.get(f"/ai/review/tasks/{task_id}")
    assert status.status_code == 200
    data = status.json()
    assert data["task"]["status"] in ["SUCCEEDED", "NEED_REVIEW"]
    assert data["result"]["taskId"] == task_id


def test_handoff_post_success_and_conflict() -> None:
    sync_resp = client.post("/ai/review/sync", json=make_payload())
    assert sync_resp.status_code == 200
    task_id = sync_resp.json()["taskId"]

    task_service = get_task_service()
    task_service.mark_need_review(task_id)

    handoff_resp = client.post(
        f"/ai/review/handoff/{task_id}",
        json={"decision": "APPROVED", "operator": "tester", "comment": "ok"},
    )
    assert handoff_resp.status_code == 200
    assert handoff_resp.json()["status"] == TaskStatus.SUCCEEDED

    conflict_resp = client.post(
        f"/ai/review/handoff/{task_id}",
        json={"decision": "APPROVED", "operator": "tester"},
    )
    assert conflict_resp.status_code == 409


def test_handoff_post_not_found_and_validation() -> None:
    not_found = client.post(
        "/ai/review/handoff/missing-task",
        json={"decision": "APPROVED", "operator": "tester"},
    )
    assert not_found.status_code == 404

    invalid = client.post(
        "/ai/review/handoff/missing-task",
        json={"decision": "INVALID", "operator": "tester"},
    )
    assert invalid.status_code == 422
