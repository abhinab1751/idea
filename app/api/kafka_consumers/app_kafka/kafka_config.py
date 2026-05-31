import os
from dataclasses import dataclass
from app.api.kafka_consumers.config.settings import settings

@dataclass
class KafkaConfig:
    bootstrap_servers: str

    security_protocol: str = "PLAINTEXT"

    sasl_mechanism: str | None = None
    sasl_username: str | None = None
    sasl_password: str | None = None

    consumer_group_id: str = "garuda-stream-engine"

    auto_offset_reset: str = "earliest"
    enable_auto_commit: bool = True

    max_poll_records: int = 50

    session_timeout_ms: int = 30000
    request_timeout_ms: int = 40000
    retry_backoff_ms: int = 500
    max_block_ms: int = 10000

def load_kafka_config() -> KafkaConfig:
    return KafkaConfig(
        bootstrap_servers=os.environ["KAFKA_BOOTSTRAP_SERVERS"],
        security_protocol=os.getenv("KAFKA_SECURITY_PROTOCOL", "SASL_SSL"),
        sasl_mechanism=os.getenv("KAFKA_SASL_MECHANISM", "PLAIN"),
        sasl_username=os.getenv("KAFKA_SASL_USERNAME"),
        sasl_password=os.getenv("KAFKA_SASL_PASSWORD"),
        consumer_group_id=os.getenv("KAFKA_CONSUMER_GROUP_ID", "garuda-stream-engine"),
        auto_offset_reset=os.getenv("KAFKA_AUTO_OFFSET_RESET", "earliest"),
        enable_auto_commit=os.getenv("KAFKA_ENABLE_AUTO_COMMIT", "false").lower() == "true",
        max_poll_records=int(os.getenv("KAFKA_MAX_POLL_RECORDS", "50")),
        session_timeout_ms=int(os.getenv("KAFKA_SESSION_TIMEOUT_MS", "30000")),
        request_timeout_ms=int(os.getenv("KAFKA_REQUEST_TIMEOUT_MS", "40000")),
        retry_backoff_ms=int(os.getenv("KAFKA_RETRY_BACKOFF_MS", "500")),
        max_block_ms=int(os.getenv("KAFKA_MAX_BLOCK_MS", "10000")),
    )


def build_consumer_config(config: KafkaConfig) -> dict:

    consumer_config = {
        "bootstrap_servers": config.bootstrap_servers,
        "security_protocol": config.security_protocol,
        "group_id": config.consumer_group_id,
        "auto_offset_reset": config.auto_offset_reset,
        "enable_auto_commit": config.enable_auto_commit,
        "max_poll_records": config.max_poll_records,
        "session_timeout_ms": config.session_timeout_ms,
        "request_timeout_ms": config.request_timeout_ms,
        "value_deserializer": None,
    }

    if config.security_protocol != "PLAINTEXT":

        consumer_config.update({
            "sasl_mechanism": config.sasl_mechanism,
            "sasl_plain_username": config.sasl_username,
            "sasl_plain_password": config.sasl_password,
        })

    return consumer_config


def build_producer_config(config: KafkaConfig) -> dict:

    producer_config = {
        "bootstrap_servers": config.bootstrap_servers,
        "security_protocol": config.security_protocol,
        "retries": 5,
        "retry_backoff_ms": config.retry_backoff_ms,
        "max_block_ms": config.max_block_ms,
        "acks": "all",
        "value_serializer": None,
    }

    if config.security_protocol != "PLAINTEXT":

        producer_config.update({
            "sasl_mechanism": config.sasl_mechanism,
            "sasl_plain_username": config.sasl_username,
            "sasl_plain_password": config.sasl_password,
        })

    return producer_config
