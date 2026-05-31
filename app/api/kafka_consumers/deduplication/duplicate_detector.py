from app.api.kafka_consumers.deduplication.hash_generator import attach_hash_fields
from app.api.kafka_consumers.deduplication.memory_store import memory_store


DUPLICATE_EXACT = "EXACT_DUPLICATE"
DUPLICATE_NEAR = "NEAR_DUPLICATE"
DUPLICATE_NONE = "NOT_DUPLICATE"


def check_duplicate_status(parsed_event: dict) -> str:
    event_hash = parsed_event.get("event_hash")
    fingerprint = parsed_event.get("content_fingerprint")

    if not event_hash or not fingerprint:
        return DUPLICATE_NONE

    if memory_store.has_event_hash(event_hash):
        return DUPLICATE_EXACT

    if memory_store.has_content_fingerprint(fingerprint):
        return DUPLICATE_NEAR

    return DUPLICATE_NONE


def register_event(parsed_event: dict) -> None:
    event_hash = parsed_event.get("event_hash")
    fingerprint = parsed_event.get("content_fingerprint")

    if event_hash:
        memory_store.register_event_hash(event_hash)
    if fingerprint:
        memory_store.register_content_fingerprint(fingerprint)


def is_duplicate(parsed_event: dict) -> bool:
    status = check_duplicate_status(parsed_event)
    return status in (DUPLICATE_EXACT, DUPLICATE_NEAR)


def detect_and_register(parsed_event: dict) -> dict:
    enriched = attach_hash_fields(parsed_event)
    duplicate_status = check_duplicate_status(enriched)

    enriched["duplicate_status"] = duplicate_status

    if duplicate_status == DUPLICATE_NONE:
        register_event(enriched)

    return enriched
