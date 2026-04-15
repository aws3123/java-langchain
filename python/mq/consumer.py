"""CLI-friendly consumer loop for async review tasks."""

from __future__ import annotations

import argparse
import time

from app.dependencies import get_ai_service
from mq.bus import get_queue
from mq.queue import InMemoryQueue
from schemas.request import ReviewRequest


class Consumer:
    def __init__(self, queue: InMemoryQueue):
        self._queue = queue

    def poll(self, interval: float = 1.0) -> None:
        ai_service = get_ai_service()
        while True:
            message = self._queue.consume()
            if not message:
                time.sleep(interval)
                continue
            request = ReviewRequest(**message)
            ai_service.process_task(str(request.taskId), request)
            print(f"Processed task {request.taskId}")


def main():
    parser = argparse.ArgumentParser(description="In-memory MQ consumer for async reviews")
    parser.add_argument("--interval", type=float, default=1.0)
    args = parser.parse_args()
    consumer = Consumer(get_queue())
    consumer.poll(interval=args.interval)


if __name__ == "__main__":
    main()
