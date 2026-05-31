import json
import logging
from kafka import KafkaProducer
from app.api.kafka_consumers.app_kafka.errors import KafkaError

from app.api.kafka_consumers.app_kafka.kafka_config import load_kafka_config, build_producer_config
from app.api.kafka_consumers.app_kafka.kafka_consumer import build_kafka_consumer, consume_events
from app.api.kafka_consumers.app_kafka.dead_letter_handler import route_to_dead_letter, flush_dead_letter_producer
from app.api.kafka_consumers.app_kafka.topic_manager import (
    PARSED_THREAT_TOPIC,
    NORMALIZED_INTELLIGENCE_TOPIC,
    CRITICAL_THREAT_TOPIC,
)

logger = logging.getLogger(__name__)

CRITICAL_SEVERITY_VALUES = {"critical"}
CRITICAL_RISK_THRESHOLD = 9.0

_producer: KafkaProducer | None = None


def _get_producer() -> KafkaProducer:
    global _producer
    if _producer is None:
        config = load_kafka_config()
        producer_kwargs = build_producer_config(config)
        producer_kwargs["value_serializer"] = lambda v: json.dumps(v).encode("utf-8")
        _producer = KafkaProducer(**producer_kwargs)
    return _producer


def _publish(topic: str, event: dict) -> None:
    producer = _get_producer()
    future = producer.send(topic, value=event)
    future.get(timeout=10)


def _is_critical(event: dict) -> bool:
    severity = event.get("severity", "").lower()
    risk_score = float(event.get("risk_score", 0))
    return severity in CRITICAL_SEVERITY_VALUES or risk_score >= CRITICAL_RISK_THRESHOLD


def _validate_normalized_event(event: dict) -> bool:
    required_fields = {
        "event_id", "vendor", "event_type", "severity",
        "risk_score", "confidence_score", "source", "timestamp",
    }
    return required_fields.issubset(event.keys())


def handle_parsed_event(event: dict) -> bool:
    if not _validate_normalized_event(event):
        raise ValueError(
            f"Normalized event missing required fields: event_id={event.get('event_id')}"
        )

    try:
        _publish(NORMALIZED_INTELLIGENCE_TOPIC, event)
        logger.info(
            "Published to %s: event_id=%s vendor=%s",
            NORMALIZED_INTELLIGENCE_TOPIC,
            event.get("event_id"),
            event.get("vendor"),
        )

        if _is_critical(event):
            _publish(CRITICAL_THREAT_TOPIC, event)
            logger.warning(
                "Critical event published to %s: event_id=%s risk_score=%s",
                CRITICAL_THREAT_TOPIC,
                event.get("event_id"),
                event.get("risk_score"),
            )

        return True

    except KafkaError as exc:
        logger.error(
            "Kafka publish failed for event_id=%s: %s",
            event.get("event_id"),
            exc,
        )
        raise


def run_intelligence_producer() -> None:
    consumer = build_kafka_consumer(
        topics=[PARSED_THREAT_TOPIC],
        group_id="garuda-intelligence-producer",
    )

    logger.info("Intelligence producer running. Consuming from %s", PARSED_THREAT_TOPIC)

    try:
        consume_events(
            consumer=consumer,
            handler=handle_parsed_event,
            dead_letter_handler=route_to_dead_letter,
        )
    finally:
        flush_dead_letter_producer()
        _flush_producer()

def publish_intelligence_event(event: dict) -> bool:
    return handle_parsed_event(event)


def _flush_producer() -> None:
    global _producer
    if _producer is not None:
        try:
            _producer.flush()
            _producer.close()
            logger.info("Intelligence producer flushed and closed.")
        except Exception as exc:
            logger.warning("Error closing intelligence producer: %s", exc)
        finally:
            _producer = None
