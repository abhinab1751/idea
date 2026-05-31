from pydantic import ValidationError
from app.api.kafka_consumers.normalization.event_schema import NormalizedThreatEvent
from app.api.kafka_consumers.app_logging.logger import get_logger

logger = get_logger(__name__)

REQUIRED_FIELDS = {
    "event_id",
    "vendor",
    "event_type",
    "severity",
    "risk_score",
    "confidence_score",
    "source",
    "timestamp",
}


def validate_raw_event(raw_event: dict) -> tuple[bool, list[str]]:
    errors = []

    if not isinstance(raw_event, dict):
        return False, ["event is not a dict"]

    missing = REQUIRED_FIELDS - set(raw_event.keys())
    if missing:
        errors.append(f"missing required fields: {sorted(missing)}")

    for field in ("event_id", "vendor", "event_type", "severity", "source", "timestamp"):
        value = raw_event.get(field)
        if value is not None and not isinstance(value, str):
            errors.append(f"field {field} must be a string")

    for field in ("risk_score", "confidence_score"):
        value = raw_event.get(field)
        if value is not None:
            try:
                float(value)
            except (TypeError, ValueError):
                errors.append(f"field {field} must be numeric")

    if errors:
        return False, errors
    return True, []


def validate_normalized_event(event: dict) -> tuple[bool, list[str]]:
    try:
        NormalizedThreatEvent(**event)
        return True, []
    except ValidationError as exc:
        errors = [f"{e['loc'][0]}: {e['msg']}" for e in exc.errors()]
        logger.warning(f"normalized event validation failed: {errors}")
        return False, errors


def is_publishable_event(event: dict) -> bool:
    valid, errors = validate_normalized_event(event)
    if not valid:
        logger.error(f"event {event.get('event_id')} failed publishability check: {errors}")
    return valid