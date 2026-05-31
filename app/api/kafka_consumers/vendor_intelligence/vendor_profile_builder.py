from datetime import datetime, timezone
from app.api.kafka_consumers.vendor_intelligence.vendor_registry import (
    VendorProfile,
    lookup_vendor,
    get_all_vendor_ids,
)
from app.api.kafka_consumers.vendor_intelligence.vendor_mapper import build_vendor_context
from app.api.kafka_consumers.app_logging.logger import get_logger

logger = get_logger(__name__)


class EnrichedVendorProfile:
    def __init__(
        self,
        vendor_id: str,
        vendor_name: str,
        normalized_name: str,
        domain: str | None,
        industry: str | None,
        criticality: str,
        tags: list[str],
        risk_score: float,
        confidence_score: float,
        threat_count: int,
        severity_distribution: dict[str, int],
        event_type_distribution: dict[str, int],
        last_seen: str,
        first_seen: str,
        compliance_flags: list[str],
        ioc_count: int,
    ):
        self.vendor_id = vendor_id
        self.vendor_name = vendor_name
        self.normalized_name = normalized_name
        self.domain = domain
        self.industry = industry
        self.criticality = criticality
        self.tags = tags
        self.risk_score = risk_score
        self.confidence_score = confidence_score
        self.threat_count = threat_count
        self.severity_distribution = severity_distribution
        self.event_type_distribution = event_type_distribution
        self.last_seen = last_seen
        self.first_seen = first_seen
        self.compliance_flags = compliance_flags
        self.ioc_count = ioc_count

    def to_dict(self) -> dict:
        return {
            "vendor_id": self.vendor_id,
            "vendor_name": self.vendor_name,
            "normalized_name": self.normalized_name,
            "domain": self.domain,
            "industry": self.industry,
            "criticality": self.criticality,
            "tags": self.tags,
            "risk_score": self.risk_score,
            "confidence_score": self.confidence_score,
            "threat_count": self.threat_count,
            "severity_distribution": self.severity_distribution,
            "event_type_distribution": self.event_type_distribution,
            "last_seen": self.last_seen,
            "first_seen": self.first_seen,
            "compliance_flags": self.compliance_flags,
            "ioc_count": self.ioc_count,
        }


def build_severity_distribution(events: list[dict]) -> dict[str, int]:
    distribution: dict[str, int] = {
        "critical": 0,
        "high": 0,
        "medium": 0,
        "low": 0,
        "unknown": 0,
    }
    for event in events:
        severity = event.get("severity", "unknown")
        if severity in distribution:
            distribution[severity] += 1
        else:
            distribution["unknown"] += 1
    return distribution


def build_event_type_distribution(events: list[dict]) -> dict[str, int]:
    distribution: dict[str, int] = {}
    for event in events:
        event_type = event.get("event_type", "unknown")
        distribution[event_type] = distribution.get(event_type, 0) + 1
    return distribution


def calculate_aggregate_risk_score(events: list[dict]) -> float:
    if not events:
        return 0.0
    scores = [float(e.get("risk_score", 0)) for e in events]
    return round(sum(scores) / len(scores), 4)


def calculate_aggregate_confidence_score(events: list[dict]) -> float:
    if not events:
        return 0.0
    scores = [float(e.get("confidence_score", 0)) for e in events]
    return round(sum(scores) / len(scores), 4)


def extract_timestamps(events: list[dict]) -> tuple[str, str]:
    timestamps = []
    for event in events:
        ts = event.get("timestamp")
        if ts:
            try:
                timestamps.append(datetime.fromisoformat(ts.replace("Z", "+00:00")))
            except Exception:
                pass
    if not timestamps:
        now = datetime.now(timezone.utc).isoformat()
        return now, now
    timestamps.sort()
    return timestamps[0].isoformat(), timestamps[-1].isoformat()


def extract_compliance_flags(events: list[dict]) -> list[str]:
    flags: set[str] = set()
    for event in events:
        compliance = event.get("compliance", {})
        if isinstance(compliance, dict):
            for flag in compliance.get("frameworks", []):
                flags.add(flag)
    return sorted(flags)


def extract_ioc_count(events: list[dict]) -> int:
    total = 0
    for event in events:
        indicators = event.get("indicators", {})
        if isinstance(indicators, dict):
            for value in indicators.values():
                if isinstance(value, list):
                    total += len(value)
    return total


def build_vendor_profile(vendor_id: str, events: list[dict]) -> EnrichedVendorProfile:
    profile = lookup_vendor(vendor_id)
    first_seen, last_seen = extract_timestamps(events)

    return EnrichedVendorProfile(
        vendor_id=vendor_id,
        vendor_name=profile.vendor_name if profile else vendor_id,
        normalized_name=profile.normalized_name if profile else vendor_id,
        domain=profile.domain if profile else None,
        industry=profile.industry if profile else None,
        criticality=profile.criticality if profile else "unknown",
        tags=profile.tags if profile else [],
        risk_score=calculate_aggregate_risk_score(events),
        confidence_score=calculate_aggregate_confidence_score(events),
        threat_count=len(events),
        severity_distribution=build_severity_distribution(events),
        event_type_distribution=build_event_type_distribution(events),
        last_seen=last_seen,
        first_seen=first_seen,
        compliance_flags=extract_compliance_flags(events),
        ioc_count=extract_ioc_count(events),
    )


def build_all_vendor_profiles(events: list[dict]) -> dict[str, dict]:
    vendor_event_map: dict[str, list[dict]] = {}
    for event in events:
        vendor_id = event.get("vendor", "unknown")
        if vendor_id not in vendor_event_map:
            vendor_event_map[vendor_id] = []
        vendor_event_map[vendor_id].append(event)

    profiles: dict[str, dict] = {}
    for vendor_id, vendor_events in vendor_event_map.items():
        try:
            profile = build_vendor_profile(vendor_id, vendor_events)
            profiles[vendor_id] = profile.to_dict()
        except Exception as exc:
            logger.error(f"failed to build profile for vendor {vendor_id}: {exc}")

    return profiles