import json
from kafka import KafkaProducer
from app.api.kafka_consumers.app_kafka.kafka_config import (
    load_kafka_config,
    build_producer_config,
)
from app.api.kafka_consumers.app_logging.logger import get_logger

logger = get_logger(__name__)

_producer: KafkaProducer | None = None


def get_producer() -> KafkaProducer:
    global _producer
    if _producer is None:
        config = build_producer_config(load_kafka_config())
        _producer = KafkaProducer(**config)
        logger.info("kafka producer initialized")
    return _producer


def publish_event(topic: str, event: dict) -> None:
    producer = get_producer()
    try:
        serialized = json.dumps(event, default=str).encode("utf-8")
        producer.send(topic, value=serialized)
        producer.flush()
        logger.debug(f"published event {event.get('event_id')} to {topic}")
    except Exception as exc:
        logger.error(f"failed to publish event to {topic}: {exc}")
        publish_to_dead_letter(event, topic, str(exc))


def publish_to_dead_letter(event: dict, origin_topic: str, reason: str) -> None:
    try:
        producer = get_producer()
        dead_letter_event = {
            **event,
            "_dead_letter_origin_topic": origin_topic,
            "_dead_letter_reason": reason,
        }
        serialized = json.dumps(dead_letter_event, default=str).encode("utf-8")
        producer.send("dead-letter-events", value=serialized)
        producer.flush()
        logger.warning(f"event {event.get('event_id')} sent to dead-letter-events from {origin_topic}")
    except Exception as exc:
        logger.error(f"failed to publish to dead-letter-events: {exc}")


def close_producer() -> None:
    global _producer
    if _producer is not None:
        _producer.close()
        _producer = None
        logger.info("kafka producer closed")