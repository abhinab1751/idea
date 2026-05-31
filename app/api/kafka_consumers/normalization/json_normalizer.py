from datetime import datetime, timezone
from app.api.kafka_consumers.normalization.event_schema import NormalizedThreatEvent
from app.api.kafka_consumers.app_logging.logger import get_logger

logger = get_logger(__name__)

VALID_SEVERITIES = {"critical", "high", "medium", "low", "unknown"}


def normalize_threat_event(raw_event: dict) -> NormalizedThreatEvent | None:
    try:
        normalized = {
            "event_id": normalize_event_id(raw_event.get("event_id", "")),
            "vendor": normalize_vendor(raw_event.get("vendor", "")),
            "event_type": normalize_event_type(raw_event.get("event_type", "")),
            "severity": normalize_severity(raw_event.get("severity", "unknown")),
            "risk_score": normalize_risk_score(raw_event.get("risk_score", 0)),
            "confidence_score": normalize_confidence_score(raw_event.get("confidence_score", 0)),
            "source": normalize_source(raw_event.get("source", "")),
            "timestamp": normalize_timestamp(raw_event.get("timestamp", "")),
        }
        return NormalizedThreatEvent(**normalized)
    except Exception as exc:
        logger.error(f"normalization failed for event {raw_event.get('event_id')}: {exc}")
        return None


def normalize_event_id(event_id: str) -> str:
    if not event_id or not isinstance(event_id, str):
        import uuid
        return str(uuid.uuid4())
    return event_id.strip()


def normalize_vendor(vendor: str) -> str:
    if not vendor or not isinstance(vendor, str):
        return "unknown"
    return vendor.strip().lower().replace(" ", "_")[:128]


def normalize_event_type(event_type: str) -> str:
    if not event_type or not isinstance(event_type, str):
        return "unknown"
    return event_type.strip().lower()


def normalize_severity(severity: str) -> str:
    if not severity or not isinstance(severity, str):
        return "unknown"
    normalized = severity.strip().lower()
    return normalized if normalized in VALID_SEVERITIES else "unknown"


def normalize_risk_score(risk_score) -> float:
    try:
        score = float(risk_score)
        return max(0.0, min(10.0, score))
    except (TypeError, ValueError):
        return 0.0


def normalize_confidence_score(confidence_score) -> float:
    try:
        score = float(confidence_score)
        return max(0.0, min(1.0, score))
    except (TypeError, ValueError):
        return 0.0


def normalize_source(source: str) -> str:
    if not source or not isinstance(source, str):
        return "unknown"
    return source.strip()


def normalize_timestamp(timestamp: str) -> str:
    if not timestamp or not isinstance(timestamp, str):
        return datetime.now(timezone.utc).isoformat()
    try:
        parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        return parsed.astimezone(timezone.utc).isoformat()
    except Exception:
        raise ValueError(f"Invalid timestamp: {timestamp}")