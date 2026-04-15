from pytest import raises

from config.settings import AppSettings
from mq import bus
from mq.producer import InMemoryProducer


def test_build_producer_returns_inmemory_for_default_backend():
    settings = AppSettings(mq_backend="inmemory")
    producer = bus._build_producer(settings)
    assert isinstance(producer, InMemoryProducer)


def test_get_queue_raises_for_non_inmemory_backend(monkeypatch):
    monkeypatch.setattr(bus, "_settings", AppSettings(mq_backend="kafka"))
    with raises(RuntimeError):
        bus.get_queue()
