"""Producer stub pushing review tasks into an in-memory queue."""

from __future__ import annotations

from mq.queue import InMemoryQueue


class Producer:
    def __init__(self, queue: InMemoryQueue) -> None:
        self._queue = queue

    def send(self, payload: dict) -> None:
        self._queue.publish(payload)
