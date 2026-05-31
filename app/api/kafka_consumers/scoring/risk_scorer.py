from app.api.kafka_consumers.scoring.severity_mapper import map_severity_to_score
from app.api.kafka_consumers.scoring.confidence_scorer import calculate_confidence_score
from app.api.kafka_consumers.scoring.vendor_criticality import get_vendor_criticality_weight


SEVERITY_WEIGHT = 0.45
CONFIDENCE_WEIGHT = 0.25
CRITICALITY_WEIGHT = 0.30

MIN_RISK_SCORE = 0.0
MAX_RISK_SCORE = 10.0


def calculate_risk_score(parsed_event: dict) -> float:
    severity_score = map_severity_to_score(parsed_event.get("severity", "LOW"))
    confidence_score = calculate_confidence_score(parsed_event)
    criticality_weight = get_vendor_criticality_weight(parsed_event.get("vendor", ""))

    raw_score = (
        (severity_score * SEVERITY_WEIGHT)
        + (confidence_score * CONFIDENCE_WEIGHT)
        + (criticality_weight * CRITICALITY_WEIGHT)
    )

    bounded_score = round(
        max(MIN_RISK_SCORE, min(MAX_RISK_SCORE, raw_score * 10)), 2
    )

    return bounded_score


def enrich_event_with_risk_score(parsed_event: dict) -> dict:
    enriched = parsed_event.copy()
    enriched["risk_score"] = calculate_risk_score(parsed_event)
    return enriched
