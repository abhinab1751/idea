import json
import time
import traceback
from kafka import KafkaConsumer, KafkaProducer
from app.api.kafka_consumers.app_kafka.kafka_config import (
    load_kafka_config,
    build_consumer_config,
    build_producer_config,
    )
from app.api.kafka_consumers.normalization.canonical_vendor_risk_schema import (
    CanonicalVendorRiskEvent,
    build_canonical_event,
)
from app.api.kafka_consumers.vendor_intelligence.vendor_mapper import build_vendor_context
from app.api.kafka_consumers.compliance.compliance_mapper import build_compliance_context
#from app.api.kafka_consumers.compliance.regulation_parser import build_regulation_context
from app.api.kafka_consumers.scoring.business_impact_scorer import build_business_impact_context
from app.api.kafka_consumers.normalization.schema_validator import is_publishable_event
from app.api.kafka_consumers.app_kafka.dead_letter_handler import route_to_dead_letter
from app.api.kafka_consumers.app_logging.logger import get_logger

logger = get_logger(__name__)

INPUT_TOPIC = "normalized-intelligence-events"
OUTPUT_TOPIC = "vendor-risk-events"
DEAD_LETTER_TOPIC = "dead-letter-events"
MAX_PUBLISH_RETRIES = 3
RETRY_BACKOFF_SECONDS = 2


def deserialize_event(raw_value: bytes) -> dict | None:
    try:
        return json.loads(raw_value.decode("utf-8"))
    except Exception as exc:
        logger.error(f"vendor_risk_producer deserialization failed: {exc}")
        return None


def build_source_context(event: dict) -> dict:
    return {
        "source_name": event.get("vendor", "unknown"),
        "source_type": event.get("event_type", "unknown"),
        "source_url": event.get("source", ""),
    }


def build_threat_context(event: dict, business_impact: dict) -> dict:
    return {
        "event_type": event.get("event_type", "unknown"),
        "threat_category": event.get("event_type", "unknown"),
        "severity": event.get("severity", "unknown"),
        "confidence_score": float(event.get("confidence_score", 0.0)),
        "risk_score": float(event.get("risk_score", 0.0)),
    }


def build_indicator_context(event: dict) -> dict:
    raw = event.get("_raw", {})
    return {
        "cves": extract_cves(event, raw),
        "ips": raw.get("ips", []),
        "domains": raw.get("domains", []),
        "emails": raw.get("emails", []),
        "hashes": raw.get("hashes", []),
    }


def extract_cves(event: dict, raw: dict) -> list[str]:
    cves = []
    cve_id = raw.get("cve_id", "")
    if cve_id:
        cves.append(cve_id)
    return cves


def build_graph_context(vendor_context: dict) -> dict:
    return {
        "affected_vendor": vendor_context.get("vendor_id", ""),
        "dependency_targets": [],
        "propagation_probability": 0.0,
    }


def build_agent_context(business_impact: dict) -> dict:
    category = business_impact.get("business_impact_category", "LOW")
    score = business_impact.get("business_impact_score", 0.0)
    requires_escalation = business_impact.get("requires_escalation", False)
    return {
        "summary": "",
        "recommended_action": "escalate" if requires_escalation else "monitor",
        "priority": category,
    }


def assemble_canonical_event(event: dict) -> CanonicalVendorRiskEvent | None:
    try:
        vendor_context = build_vendor_context(event)
        compliance_context = build_compliance_context(event, vendor_context)
        regulation_context ={}
        
        business_impact = build_business_impact_context(
            risk_score=float(event.get("risk_score", 0.0)),
            severity=event.get("severity", "unknown"),
            vendor_context=vendor_context,
            compliance_risk=compliance_context.get("requires_immediate_action", False),
        )

        canonical = build_canonical_event(
            event_id=event.get("event_id", ""),
            timestamp=event.get("timestamp", ""),
            source=build_source_context(event),
            vendor={
                "vendor_id": vendor_context.get("vendor_id", ""),
                "vendor_name": vendor_context.get("vendor_name", ""),
                "vendor_category": vendor_context.get("industry", ""),
                "vendor_tier": vendor_context.get("vendor_tier", "unknown"),
                "vendor_criticality": map_criticality_to_score(
                    vendor_context.get("criticality", "unknown")
                ),
            },
            threat=build_threat_context(event, business_impact),
            indicators=build_indicator_context(event),
            compliance={
                "frameworks": regulation_context.get("applicable_frameworks", []),
                "compliance_risk": compliance_context.get("requires_immediate_action", False),
                "compliance_score": float(
                    len(regulation_context.get("breached_frameworks", [])) * 2.0
                ),
            },
            graph_context=build_graph_context(vendor_context),
            agent_context=build_agent_context(business_impact),
        )
        return canonical
    except Exception as exc:
        logger.error(f"canonical event assembly failed for {event.get('event_id')}: {exc}")
        traceback.print_exc()
        return None


def map_criticality_to_score(criticality: str) -> float:
    mapping = {
        "critical": 10.0,
        "high": 7.5,
        "medium": 5.0,
        "low": 2.5,
        "unknown": 0.0,
    }
    return mapping.get(criticality.lower(), 0.0)


def publish_with_retry(
    producer: KafkaProducer,
    topic: str,
    payload: bytes,
    event_id: str,
) -> bool:
    for attempt in range(1, MAX_PUBLISH_RETRIES + 1):
        try:
            producer.send(topic, value=payload)
            producer.flush()
            logger.info(f"published canonical event {event_id} to {topic}")
            return True
        except Exception as exc:
            logger.warning(
                f"publish attempt {attempt}/{MAX_PUBLISH_RETRIES} failed "
                f"for event {event_id}: {exc}"
            )
            if attempt < MAX_PUBLISH_RETRIES:
                time.sleep(RETRY_BACKOFF_SECONDS * attempt)
    logger.error(f"all publish retries exhausted for event {event_id}")
    return False


def run_vendor_risk_producer() -> None:
    logger.info("vendor_risk_producer started")
    config = load_kafka_config()

    consumer_config = build_consumer_config(config)
    consumer_config["group_id"] = "vendor-risk-producer-group"

    producer_config = build_producer_config(config)

    consumer = KafkaConsumer(INPUT_TOPIC, **consumer_config)
    producer = KafkaProducer(**producer_config)

    for message in consumer:
        raw_event = deserialize_event(message.value)
        if raw_event is None:
            route_to_dead_letter(
                raw_event={},
                exc=ValueError("deserialization failed"),
            )
            continue

        canonical = assemble_canonical_event(raw_event)
        if canonical is None:
            route_to_dead_letter(
                raw_event=raw_event,
                
                exc = ValueError("canonical assembly failed"),
            )
            continue

        canonical_dict = canonical.model_dump()
        payload = json.dumps(canonical_dict, default=str).encode("utf-8")

        published = publish_with_retry(
            producer=producer,
            topic=OUTPUT_TOPIC,
            payload=payload,
            event_id=canonical.event_id,
        )

        if not published:
            route_to_dead_letter(
                raw_event=raw_event,
                
                exc = RuntimeError("kafka publish failed after retries"),
            )