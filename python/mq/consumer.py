"""CLI-friendly consumer loop with selectable MQ backend."""

from __future__ import annotations

import argparse
import json
import time

from app.dependencies import get_ai_service
from config.settings import AppSettings
from mq.bus import get_queue
from schemas.request import ReviewRequest


class Consumer:
    def __init__(self, settings: AppSettings | None = None):
        self._settings = settings or AppSettings()

    def _process_payload(self, payload: dict) -> None:
        request = ReviewRequest(**payload)
        ai_service = get_ai_service()
        ai_service.process_task(str(request.taskId), request)
        print(f"Processed task {request.taskId}")

    def _poll_inmemory(self, interval: float) -> None:
        queue = get_queue()
        while True:
            message = queue.consume()
            if not message:
                time.sleep(interval)
                continue
            self._process_payload(message)

    def _poll_kafka(self) -> None:
        from kafka import KafkaConsumer

        consumer = KafkaConsumer(
            self._settings.mq_topic,
            bootstrap_servers=[item.strip() for item in self._settings.kafka_bootstrap.split(",") if item.strip()],
            value_deserializer=lambda b: json.loads(b.decode("utf-8")),
            group_id=self._settings.mq_consumer_group,
            auto_offset_reset="earliest",
            enable_auto_commit=True,
        )
        for message in consumer:
            self._process_payload(message.value)

    def _poll_rabbitmq(self) -> None:
        import asyncio

        async def _consume() -> None:
            from aio_pika import connect_robust

            connection = await connect_robust(self._settings.rabbitmq_url)
            async with connection:
                channel = await connection.channel()
                exchange = await channel.declare_exchange(self._settings.mq_exchange, durable=True)
                queue = await channel.declare_queue(self._settings.mq_queue_name, durable=True)
                await queue.bind(exchange, routing_key=self._settings.mq_queue_name)
                async with queue.iterator() as queue_iter:
                    async for message in queue_iter:
                        async with message.process():
                            payload = json.loads(message.body.decode("utf-8"))
                            self._process_payload(payload)

        asyncio.run(_consume())

    def poll(self, interval: float = 1.0) -> None:
        if self._settings.mq_backend == "inmemory":
            self._poll_inmemory(interval)
            return
        if self._settings.mq_backend == "kafka":
            self._poll_kafka()
            return
        if self._settings.mq_backend == "rabbitmq":
            self._poll_rabbitmq()
            return
        raise ValueError(f"Unsupported mq backend: {self._settings.mq_backend}")


def main():
    parser = argparse.ArgumentParser(description="MQ consumer for async reviews")
    parser.add_argument("--interval", type=float, default=1.0)
    args = parser.parse_args()
    consumer = Consumer()
    consumer.poll(interval=args.interval)


if __name__ == "__main__":
    main()
