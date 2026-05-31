SOURCE_CONFIDENCE_MAP = {
    "cisa": 1.0,
    "nvd": 0.95,
    "otx": 0.80,
    "abuseipdb": 0.75,
    "newsapi": 0.60,
    "rss": 0.50,
    "openphish": 0.70,
    "unknown": 0.30,
}

DEFAULT_SOURCE_CONFIDENCE = 0.30

FIELD_PRESENCE_WEIGHTS = {
    "vendor": 0.25,
    "event_type": 0.20,
    "severity": 0.20,
    "source": 0.15,
    "timestamp": 0.10,
    "affected_systems": 0.10,
}


def get_source_confidence(source: str) -> float:
    normalized = source.strip().lower() if source else "unknown"
    return SOURCE_CONFIDENCE_MAP.get(normalized, DEFAULT_SOURCE_CONFIDENCE)


def calculate_field_completeness_score(parsed_event: dict) -> float:
    total_weight = 0.0
    for field, weight in FIELD_PRESENCE_WEIGHTS.items():
        value = parsed_event.get(field)
        if value is not None and value != "" and value != []:
            total_weight += weight
    return round(total_weight, 4)


def calculate_confidence_score(parsed_event: dict) -> float:
    source_score = source_score = get_source_confidence(
    parsed_event.get("source_type", "unknown")
)
    completeness_score = calculate_field_completeness_score(parsed_event)

    raw_confidence = (source_score * 0.60) + (completeness_score * 0.40)
    bounded_confidence = round(max(0.0, min(1.0, raw_confidence)), 4)

    return bounded_confidence
