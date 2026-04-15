"""Producer abstractions for MQ backends."""

from __future__ import annotations

import json
import threading
from typing import Protocol

from mq.queue import InMemoryQueue


class ProducerProtocol(Protocol):
    def send(self, payload: dict) -> None:
        ...


class InMemoryProducer:
    def __init__(self, queue: InMemoryQueue) -> None:
        self._queue = queue

    def send(self, payload: dict) -> None:
        self._queue.publish(payload)


class KafkaProducerAdapter:
    def __init__(self, bootstrap_servers: str, topic: str) -> None:
        from kafka import KafkaProducer

        self._topic = topic
        self._producer = KafkaProducer(
            bootstrap_servers=[item.strip() for item in bootstrap_servers.split(",") if item.strip()],
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        )

    def send(self, payload: dict) -> None:
        future = self._producer.send(self._topic, payload)
        future.get(timeout=10)


class RabbitMQProducerAdapter:
    def __init__(self, url: str, exchange: str, routing_key: str) -> None:
        self._url = url
        self._exchange = exchange
        self._routing_key = routing_key

    def send(self, payload: dict) -> None:
        import asyncio

        async def _publish() -> None:
            from aio_pika import Message, connect_robust

            connection = await connect_robust(self._url)
            async with connection:
                channel = await connection.channel()
                exchange = await channel.declare_exchange(self._exchange, durable=True)
                body = json.dumps(payload).encode("utf-8")
                await exchange.publish(Message(body=body), routing_key=self._routing_key)

        try:
            asyncio.get_running_loop()
        except RuntimeError:
            asyncio.run(_publish())
            return

        error_holder: dict[str, Exception] = {}

        def _runner() -> None:
            try:
                asyncio.run(_publish())
            except Exception as exc:  # pragma: no cover
                error_holder["exc"] = exc

        thread = threading.Thread(target=_runner, daemon=True)
        thread.start()
        thread.join()
        if "exc" in error_holder:
            raise error_holder["exc"]
