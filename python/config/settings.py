from typing import Literal

from pydantic_settings import BaseSettings


class AppSettings(BaseSettings):
    app_env: str = "dev"
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    mysql_url: str = "mysql://user:pass@localhost:3306/review"
    redis_url: str = "redis://localhost:6379/0"

    kafka_bootstrap: str = "localhost:9092"
    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"

    persistence_backend: Literal["sql", "inmemory"] = "sql"

    mq_backend: Literal["inmemory", "kafka", "rabbitmq"] = "inmemory"
    mq_topic: str = "ai.review.tasks"
    mq_queue_name: str = "ai.review.tasks"
    mq_exchange: str = "ai.review.exchange"
    mq_consumer_group: str = "ai-review-consumer"

    minio_endpoint: str = "http://localhost:9000"
    minio_access_key: str = "admin"
    minio_secret_key: str = "admin123"
    minio_bucket: str = "review-reports"

    vector_db_url: str = "postgresql://vector:vector@localhost:5432/vector"
    vector_backend: Literal["pgvector", "stub"] = "pgvector"
    pgvector_table: str = "incident_vectors"
    pgvector_top_k: int = 5

    llm_api_base: str = "https://api.openai.com/v1"
    llm_api_key: str = "REPLACE_ME"
    embedding_model: str = "text-embedding-3-small"
    embedding_timeout_seconds: int = 10

    telemetry_backend: Literal["logging", "noop"] = "logging"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
    }
