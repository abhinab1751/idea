import json
from pathlib import Path

from kafka import KafkaConsumer

from app.api.kafka_consumers.app_kafka.kafka_config import load_kafka_config, build_consumer_config
from app.api.kafka_consumers.app_kafka.dead_letter_handler import route_to_dead_letter
from app.api.kafka_consumers.app_kafka.kafka_producer import publish_event
from app.api.kafka_consumers.app_logging.logger import get_logger

from app.api.kafka_consumers.parsing.text_cleaner import clean_raw_text
from app.api.kafka_consumers.parsing.vendor_extractor import extract_vendor
from app.api.kafka_consumers.parsing.threat_classifier import classify_threat
from app.api.kafka_consumers.scoring.severity_mapper import map_score_to_severity
from app.api.kafka_consumers.deduplication.duplicate_detector import detect_and_register, DUPLICATE_NONE
from app.api.kafka_consumers.scoring.risk_scorer import calculate_risk_score
from app.api.kafka_consumers.scoring.confidence_scorer import calculate_confidence_score
from app.api.kafka_consumers.normalization.json_normalizer import normalize_threat_event
from app.api.kafka_consumers.normalization.schema_validator import is_publishable_event
from app.api.kafka_consumers.normalization.schema_versioning import attach_schema_version


logger = get_logger(__name__)
OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "vendor_intelligence.jsonl"

CRITICAL_TOPIC = "critical-threat-events"
INTELLIGENCE_TOPIC = "normalized-intelligence-events"

RAW_TOPICS = [
    "raw-news-events",
    "raw-cve-events",
    "raw-cisa-events",
    "raw-phishing-events",
    "raw-abuseipdb-events",
    "raw-otx-events",
    "raw-abuseipdb-events",
]


def publish_critical_event(event: dict) -> None:
    publish_event(CRITICAL_TOPIC, event)


def publish_intelligence_event(event: dict) -> None:
    publish_event(INTELLIGENCE_TOPIC, event)


def deserialize_event(raw_value: bytes) -> dict | None:
    try:
        return json.loads(raw_value.decode("utf-8"))
    except Exception as exc:
        logger.error(f"deserialization failed: {exc}")
        return None


def process_raw_event(event: dict) -> dict | None:
    """
    Take a raw Kafka event, clean and enrich it, normalize it, validate it,
    and return the final publishable intelligence event.
    """
    raw_block = event.get("_raw", {}) if isinstance(event, dict) else {}
    raw_text = " ".join(
        str(raw_block.get(key, "")) for key in ("title", "description", "content", "source_name")
    ).strip()

    cleaned_text, _ioc_markers = clean_raw_text(raw_text)

    if not event.get("vendor") or event.get("vendor") == "unknown":
        extracted_vendor = extract_vendor(cleaned_text)
        if extracted_vendor and extracted_vendor != "unknown":
            event["vendor"] = extracted_vendor

    event["event_type"] = classify_threat(cleaned_text)

    event["risk_score"] = calculate_risk_score(event)
    event["severity"] = map_score_to_severity(event["risk_score"])
    event["confidence_score"] = calculate_confidence_score(event)

    normalized = normalize_threat_event(event)
    if normalized is None:
        return None

    normalized_dict = normalized.model_dump()
    normalized_dict = attach_schema_version(normalized_dict)

    if not is_publishable_event(normalized_dict):
        return None

    return normalized_dict


def run_raw_event_consumer() -> None:
    logger.info("raw_event_consumer started")

    kafka_config = build_consumer_config(load_kafka_config())
    kafka_config["group_id"] = "raw-event-consumer-group"

    consumer = KafkaConsumer(*RAW_TOPICS, **kafka_config)

    try:
        for message in consumer:
            event = deserialize_event(message.value)

            if event is None:
                route_to_dead_letter(
                    raw_event={},
                    exc=ValueError("deserialization failed"),
                )
                continue

            dedup_result = detect_and_register(event)

            if dedup_result.get("duplicate_status") != DUPLICATE_NONE:
                logger.info(
                    "duplicate event skipped: event_id=%s status=%s",
                    dedup_result.get("event_id"),
                    dedup_result.get("duplicate_status"),
                )
                continue

            processed = process_raw_event(dedup_result)

            if processed is None:
                route_to_dead_letter(
                    raw_event=event,
                    exc=ValueError("processing or validation failed"),
                )
                continue

            publish_intelligence_event(processed)

            with open(OUTPUT_FILE, "a", encoding="utf-8") as f:
                f.write(json.dumps(processed))
                f.write("\n")

            severity = str(processed.get("severity", "")).strip().upper()
            logger.info(f"evaluating escalation severity={severity}")

            if severity in ["CRITICAL", "HIGH"]:
                logger.warning(
                    f"critical threat escalated: {processed.get('event_id')}"
                )
                publish_critical_event(processed)

    except KeyboardInterrupt:
        logger.info("raw_event_consumer stopped by user")

    except Exception as exc:
        logger.error(f"raw_event_consumer fatal error: {exc}")

    finally:
        try:
            consumer.close()
        except Exception as exc:
            logger.warning(f"error while closing consumer: {exc}")
        logger.info("raw_event_consumer closed")


if __name__ == "__main__":
    run_raw_event_consumer()