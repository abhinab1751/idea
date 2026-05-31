SEVERITY_SCORE_MAP = {
    "CRITICAL": 1.0,
    "HIGH": 0.75,
    "MEDIUM": 0.50,
    "LOW": 0.25,
    "INFORMATIONAL": 0.10,
}

DEFAULT_SEVERITY_SCORE = 0.25


def map_severity_to_score(severity: str) -> float:
    normalized = severity.strip().upper()
    return SEVERITY_SCORE_MAP.get(normalized, DEFAULT_SEVERITY_SCORE)


def map_score_to_severity(score: float) -> str:
    if score >= 0.90:
        return "CRITICAL"
    if score >= 0.70:
        return "HIGH"
    if score >= 0.45:
        return "MEDIUM"
    if score >= 0.20:
        return "LOW"
    return "INFORMATIONAL"


def normalize_severity_field(parsed_event: dict) -> dict:
    enriched = parsed_event.copy()
    raw_severity = parsed_event.get("severity", "LOW")
    enriched["severity"] = raw_severity.strip().upper() if raw_severity else "LOW"
    return enriched
