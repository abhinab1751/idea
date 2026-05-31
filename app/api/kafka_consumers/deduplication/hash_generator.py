import hashlib
import json


HASH_FIELDS = ["vendor", "event_type", "severity", "source"]


def generate_event_hash(parsed_event: dict) -> str:
    hash_payload = {field: parsed_event.get(field, "") for field in HASH_FIELDS}
    canonical = json.dumps(hash_payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def generate_content_fingerprint(parsed_event: dict) -> str:
    vendor = str(parsed_event.get("vendor", "")).strip().lower()
    event_type = str(parsed_event.get("event_type", "")).strip().lower()
    severity = str(parsed_event.get("severity", "")).strip().lower()
    raw = f"{vendor}|{event_type}|{severity}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest()


def attach_hash_fields(parsed_event: dict) -> dict:
    enriched = parsed_event.copy()
    enriched["event_hash"] = generate_event_hash(parsed_event)
    enriched["content_fingerprint"] = generate_content_fingerprint(parsed_event)
    return enriched
