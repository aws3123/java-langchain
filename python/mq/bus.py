"""Shared queue/producers for in-memory MQ simulation."""

from __future__ import annotations

from mq.producer import Producer
from mq.queue import InMemoryQueue

queue = InMemoryQueue()
producer = Producer(queue)


def get_queue() -> InMemoryQueue:
    return queue


def get_producer() -> Producer:
    return producer
