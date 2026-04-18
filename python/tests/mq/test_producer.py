from unittest.mock import Mock

from mq.producer import InMemoryProducer, KafkaProducerAdapter, RabbitMQProducerAdapter
from mq.queue import InMemoryQueue


def test_inmemory_producer_pushes_message():
    queue = InMemoryQueue()
    producer = InMemoryProducer(queue)
    producer.send({"k": "v"})
    assert queue.consume() == {"k": "v"}


def test_kafka_producer_send_calls_client(monkeypatch):
    mock_future = Mock()
    mock_future.get = Mock()
    mock_client = Mock()
    mock_client.send = Mock(return_value=mock_future)

    def fake_init(self, bootstrap_servers, topic):
        self._topic = topic
        self._producer = mock_client

    monkeypatch.setattr("mq.producer.KafkaProducerAdapter.__init__", fake_init)

    producer = KafkaProducerAdapter("localhost:9092", "ai.review.tasks")
    producer.send({"a": 1})
    assert mock_client.send.called
    assert mock_future.get.called


def test_rabbitmq_producer_send_uses_asyncio(monkeypatch):
    run_called = {"value": False}

    def fake_run(coro):
        run_called["value"] = True
        try:
            coro.close()
        except Exception:
            pass

    monkeypatch.setattr("asyncio.run", fake_run)
    producer = RabbitMQProducerAdapter("amqp://guest:guest@localhost:5672/", "ex", "rk")
    producer.send({"x": 1})
    assert run_called["value"] is True


def test_rabbitmq_producer_send_with_running_loop_uses_thread(monkeypatch):
    class DummyLoop:
        pass

    run_called = {"value": False}

    def fake_get_running_loop():
        return DummyLoop()

    def fake_run(coro):
        run_called["value"] = True
        try:
            coro.close()
        except Exception:
            pass

    monkeypatch.setattr("asyncio.get_running_loop", fake_get_running_loop)
    monkeypatch.setattr("asyncio.run", fake_run)

    producer = RabbitMQProducerAdapter("amqp://guest:guest@localhost:5672/", "ex", "rk")
    producer.send({"x": 1})

    assert run_called["value"] is True
