.PHONY: install dev server consumer test format lint

install:
	uv sync

dev:
	uv run uvicorn app.main:app --reload --host 0.0.0.0 --port $$APP_PORT

consumer:
	uv run python mq/consumer.py

test:
	uv run pytest

format:
	uv run black .

lint:
	uv run ruff check .
