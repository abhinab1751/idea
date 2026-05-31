import json
import logging
from datetime import datetime, timezone
from kafka import KafkaProducer
from kafka.errors import KafkaError

from app.api.kafka_consumers.app_kafka.kafka_config import load_kafka_config, build_producer_config
from app.api.kafka_consumers.app_kafka.topic_manager import DEAD_LETTER_TOPIC

logger = logging.getLogger(__name__)

_producer: KafkaProducer | None = None


def _get_producer() -> KafkaProducer:
    global _producer
    if _producer is None:
        config = load_kafka_config()
        producer_kwargs = build_producer_config(config)
        producer_kwargs["value_serializer"] = lambda v: json.dumps(v).encode("utf-8")
        _producer = KafkaProducer(**producer_kwargs)
    return _producer


def build_dead_letter_envelope(raw_event: dict, exc: Exception) -> dict:
    return {
        "failed_event": raw_event,
        "error_type": type(exc).__name__,
        "error_message": str(exc),
        "dead_letter_timestamp": datetime.now(timezone.utc).isoformat(),
        "source_event_id": raw_event.get("event_id", "unknown"),
        "source_vendor": raw_event.get("vendor", "unknown"),
        "source_topic": raw_event.get("_meta", {}).get("source_topic", "unknown"),
    }


def route_to_dead_letter(raw_event: dict, exc: Exception) -> None:
    envelope = build_dead_letter_envelope(raw_event, exc)

    try:
        producer = _get_producer()
        future = producer.send(DEAD_LETTER_TOPIC, value=envelope)
        future.get(timeout=10)
        logger.warning(
            "Dead-lettered event_id=%s error=%s",
            envelope["source_event_id"],
            envelope["error_message"],
        )
    except KafkaError as kafka_exc:
        logger.critical(
            "Failed to publish dead-letter for event_id=%s: %s",
            envelope["source_event_id"],
            kafka_exc,
        )
    except Exception as unexpected_exc:
        logger.critical(
            "Unexpected error in dead_letter_handler for event_id=%s: %s",
            envelope["source_event_id"],
            unexpected_exc,
        )


def flush_dead_letter_producer() -> None:
    global _producer
    if _producer is not None:
        try:
            _producer.flush()
            _producer.close()
            logger.info("Dead-letter producer flushed and closed.")
        except Exception as exc:
            logger.warning("Error closing dead-letter producer: %s", exc)
        finally:
            _producer = None

def send_to_dead_letter(event: dict, reason: str):
    return route_to_dead_letter(event, reason)
