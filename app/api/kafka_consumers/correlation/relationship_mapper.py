from app.api.kafka_consumers.app_logging.logger import get_logger

logger = get_logger(__name__)


def map_vendor_relationships(events: list[dict]) -> dict[str, set[str]]:
    relationships: dict[str, set[str]] = {}
    for event in events:
        vendor = event.get("vendor", "unknown")
        event_type = event.get("event_type", "unknown")
        if vendor not in relationships:
            relationships[vendor] = set()
        relationships[vendor].add(event_type)
    return relationships


def map_shared_event_types(events: list[dict]) -> dict[str, list[str]]:
    event_type_to_vendors: dict[str, list[str]] = {}
    for event in events:
        vendor = event.get("vendor", "unknown")
        event_type = event.get("event_type", "unknown")
        if event_type not in event_type_to_vendors:
            event_type_to_vendors[event_type] = []
        if vendor not in event_type_to_vendors[event_type]:
            event_type_to_vendors[event_type].append(vendor)
    return event_type_to_vendors


def map_severity_relationships(events: list[dict]) -> dict[str, list[str]]:
    severity_to_vendors: dict[str, list[str]] = {}
    for event in events:
        vendor = event.get("vendor", "unknown")
        severity = event.get("severity", "unknown")
        if severity not in severity_to_vendors:
            severity_to_vendors[severity] = []
        if vendor not in severity_to_vendors[severity]:
            severity_to_vendors[severity].append(vendor)
    return severity_to_vendors


def build_relationship_map(events: list[dict]) -> dict:
    if not events:
        return {}
    return {
        "vendor_to_event_types": {
            k: list(v) for k, v in map_vendor_relationships(events).items()
        },
        "event_type_to_vendors": map_shared_event_types(events),
        "severity_to_vendors": map_severity_relationships(events),
    }


def extract_co_occurring_vendors(events: list[dict]) -> list[tuple[str, str]]:
    source_to_vendors: dict[str, set[str]] = {}
    for event in events:
        source = event.get("source", "unknown")
        vendor = event.get("vendor", "unknown")
        if source not in source_to_vendors:
            source_to_vendors[source] = set()
        source_to_vendors[source].add(vendor)

    pairs: list[tuple[str, str]] = []
    for vendors in source_to_vendors.values():
        vendor_list = sorted(vendors)
        for i in range(len(vendor_list)):
            for j in range(i + 1, len(vendor_list)):
                pair = (vendor_list[i], vendor_list[j])
                if pair not in pairs:
                    pairs.append(pair)
    return pairs