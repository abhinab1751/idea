from app.api.kafka_consumers.app_logging.logger import get_logger

logger = get_logger(__name__)

CURRENT_SCHEMA_VERSION = "1.0.0"

SUPPORTED_SCHEMA_VERSIONS = {
    "1.0.0",
}

SCHEMA_VERSION_FIELD = "_schema_version"


def attach_schema_version(event: dict) -> dict:
    event[SCHEMA_VERSION_FIELD] = CURRENT_SCHEMA_VERSION
    return event


def extract_schema_version(event: dict) -> str:
    return event.get(SCHEMA_VERSION_FIELD, "unknown")


def is_supported_version(event: dict) -> bool:
    version = extract_schema_version(event)
    supported = version in SUPPORTED_SCHEMA_VERSIONS
    if not supported:
        logger.warning(
            f"unsupported schema version {version} for event {event.get('event_id')}"
        )
    return supported


def migrate_event(event: dict) -> dict | None:
    version = extract_schema_version(event)

    if version == "1.0.0":
        return event

    if version == "unknown":
        logger.warning(
            f"event {event.get('event_id')} has no schema version — attempting forward migration"
        )
        return attach_schema_version(event)

    logger.error(
        f"no migration path from schema version {version} for event {event.get('event_id')}"
    )
    return None


def is_backward_compatible(event: dict) -> bool:
    version = extract_schema_version(event)
    if version == "unknown":
        return False
    try:
        major = int(version.split(".")[0])
        current_major = int(CURRENT_SCHEMA_VERSION.split(".")[0])
        return major == current_major
    except Exception as exc:
        logger.error(f"version compatibility check failed: {exc}")
        return False