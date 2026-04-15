"""MQ backend factory and singleton accessors."""

from __future__ import annotations

from config.settings import AppSettings
from mq.producer import (
    InMemoryProducer,
    KafkaProducerAdapter,
    ProducerProtocol,
    RabbitMQProducerAdapter,
)
from mq.queue import InMemoryQueue

_settings = AppSettings()

_queue = InMemoryQueue()
_producer: ProducerProtocol | None = None


def _build_producer(settings: AppSettings) -> ProducerProtocol:
    if settings.mq_backend == "inmemory":
        return InMemoryProducer(_queue)
    if settings.mq_backend == "kafka":
        return KafkaProducerAdapter(settings.kafka_bootstrap, settings.mq_topic)
    if settings.mq_backend == "rabbitmq":
        return RabbitMQProducerAdapter(settings.rabbitmq_url, settings.mq_exchange, settings.mq_queue_name)
    raise ValueError(f"Unsupported mq backend: {settings.mq_backend}")


def get_queue() -> InMemoryQueue:
    if _settings.mq_backend != "inmemory":
        raise RuntimeError("get_queue() is only available when MQ_BACKEND=inmemory")
    return _queue


def get_producer() -> ProducerProtocol:
    global _producer
    if _producer is None:
        _producer = _build_producer(_settings)
    return _producer
