"""Simple in-memory queue to simulate MQ producer/consumer."""

from __future__ import annotations

from collections import deque
from typing import Deque, Optional


class InMemoryQueue:
    def __init__(self) -> None:
        self._queue: Deque[dict] = deque()

    def publish(self, message: dict) -> None:
        self._queue.append(message)

    def consume(self) -> Optional[dict]:
        if self._queue:
            return self._queue.popleft()
        return None
