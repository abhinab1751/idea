import json
import logging
from typing import Callable, Optional
from kafka import KafkaConsumer
from app.api.kafka_consumers.app_kafka.errors import KafkaError, CommitFailedError

from app.api.kafka_consumers.app_kafka.kafka_config import load_kafka_config, build_consumer_config

logger = logging.getLogger(__name__)


def build_kafka_consumer(
    topics: list[str],
    group_id: Optional[str] = None,
) -> KafkaConsumer:
    config = load_kafka_config()
    consumer_kwargs = build_consumer_config(config)

    if group_id:
        consumer_kwargs["group_id"] = group_id

    consumer_kwargs["value_deserializer"] = lambda raw: json.loads(raw.decode("utf-8"))

    consumer = KafkaConsumer(*topics, **consumer_kwargs)
    logger.info("KafkaConsumer subscribed to topics: %s", topics)
    return consumer


def consume_events(
    consumer: KafkaConsumer,
    handler: Callable[[dict], bool],
    dead_letter_handler: Optional[Callable[[dict, Exception], None]] = None,
    poll_timeout_ms: int = 1000,
) -> None:
    try:
        while True:
            records = consumer.poll(timeout_ms=poll_timeout_ms)

            if not records:
                continue

            for partition, messages in records.items():
                for message in messages:
                    raw_event = message.value

                    if not isinstance(raw_event, dict):
                        logger.warning(
                            "Skipping non-dict message on partition %s offset %s",
                            partition,
                            message.offset,
                        )
                        continue

                    try:
                        success = handler(raw_event)

                        if not success:
                            raise ValueError(
                                f"Handler returned failure for event_id={raw_event.get('event_id')}"
                            )

                    except Exception as exc:
                        logger.error(
                            "Handler failed for event_id=%s: %s",
                            raw_event.get("event_id"),
                            exc,
                        )
                        if dead_letter_handler:
                            dead_letter_handler(raw_event, exc)

            try:
                consumer.commit()
            except CommitFailedError as exc:
                logger.error("Kafka offset commit failed: %s", exc)

    except KafkaError as exc:
        logger.critical("KafkaConsumer fatal error: %s", exc)
        raise

    finally:
        consumer.close()
        logger.info("KafkaConsumer closed.")


def close_consumer(consumer: KafkaConsumer) -> None:
    try:
        consumer.close()
        logger.info("KafkaConsumer closed cleanly.")
    except Exception as exc:
        logger.warning("Error closing KafkaConsumer: %s", exc)
