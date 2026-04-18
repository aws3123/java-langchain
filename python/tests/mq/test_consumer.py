from unittest.mock import Mock

from config.settings import AppSettings
from mq.consumer import Consumer


def test_consumer_routes_to_inmemory_poll(monkeypatch):
    consumer = Consumer(AppSettings(mq_backend="inmemory"))
    called = {"v": False}

    def fake_poll(interval):
        called["v"] = True
        raise RuntimeError("stop")

    monkeypatch.setattr(consumer, "_poll_inmemory", fake_poll)
    try:
        consumer.poll(interval=0.01)
    except RuntimeError:
        pass
    assert called["v"]


def test_consumer_process_payload_calls_ai_service(monkeypatch):
    payload = {
        "projectId": "p1",
        "repo": "repo",
        "branch": "main",
        "files": [{"path": "a.py", "diff": "+1"}],
        "mode": "ASYNC",
        "riskPreferences": {},
        "metadata": {},
    }
    mock_ai_service = Mock()
    monkeypatch.setattr("mq.consumer.get_ai_service", lambda: mock_ai_service)

    consumer = Consumer(AppSettings(mq_backend="inmemory"))
    consumer._process_payload(payload)
    assert mock_ai_service.process_task.called
