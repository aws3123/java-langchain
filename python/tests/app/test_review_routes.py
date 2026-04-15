from fastapi.testclient import TestClient

from app.main import app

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
    assert data["task"]["status"] == "SUCCEEDED"
    assert data["result"]["taskId"] == task_id
