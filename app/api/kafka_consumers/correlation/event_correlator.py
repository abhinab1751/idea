import hashlib
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

CORRELATION_WINDOW_SECONDS = 3600
MAX_CORRELATED_EVENTS = 10

CORRELATION_KEYS = [
    "vendor",
    "event_type",
    "severity",
]

CVE_CORRELATION_WEIGHT = 3.0
VENDOR_MATCH_WEIGHT = 2.0
EVENT_TYPE_MATCH_WEIGHT = 1.5
SEVERITY_MATCH_WEIGHT = 1.0
THREAT_ACTOR_MATCH_WEIGHT = 3.5
MALWARE_FAMILY_MATCH_WEIGHT = 2.5
IOC_IP_MATCH_WEIGHT = 2.0
IOC_DOMAIN_MATCH_WEIGHT = 1.5
IOC_HASH_MATCH_WEIGHT = 3.0

CORRELATION_SCORE_THRESHOLD = 3.0


@dataclass
class CorrelatedEventGroup:
    correlation_id: str
    anchor_event_id: str
    correlated_event_ids: list[str] = field(default_factory=list)
    shared_vendor: str = "unknown"
    shared_event_type: str = "unknown"
    shared_severity: str = "unknown"
    correlation_score: float = 0.0
    first_seen: str = ""
    last_seen: str = ""
    event_count: int = 0


def _generate_correlation_id(anchor_event_id: str, vendor: str, event_type: str) -> str:
    raw = f"{vendor}:{event_type}:{anchor_event_id}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def _parse_timestamp(ts: str) -> float:
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def _within_correlation_window(ts_a: str, ts_b: str) -> bool:
    return abs(_parse_timestamp(ts_a) - _parse_timestamp(ts_b)) <= CORRELATION_WINDOW_SECONDS


def _extract_meta(event: dict) -> dict:
    return event.get("_meta", {})


def _score_event_pair(anchor: dict, candidate: dict) -> float:
    score = 0.0

    if anchor.get("vendor") == candidate.get("vendor") and anchor.get("vendor") != "unknown":
        score += VENDOR_MATCH_WEIGHT

    if anchor.get("event_type") == candidate.get("event_type"):
        score += EVENT_TYPE_MATCH_WEIGHT

    if anchor.get("severity") == candidate.get("severity"):
        score += SEVERITY_MATCH_WEIGHT

    anchor_meta = _extract_meta(anchor)
    candidate_meta = _extract_meta(candidate)

    anchor_iocs = anchor_meta.get("iocs", {})
    candidate_iocs = candidate_meta.get("iocs", {})

    anchor_cves = set(anchor_iocs.get("cves", []))
    candidate_cves = set(candidate_iocs.get("cves", []))
    if anchor_cves & candidate_cves:
        score += CVE_CORRELATION_WEIGHT

    anchor_actors = set(a.lower() for a in anchor_iocs.get("threat_actor_names", []))
    candidate_actors = set(a.lower() for a in candidate_iocs.get("threat_actor_names", []))
    if anchor_actors & candidate_actors:
        score += THREAT_ACTOR_MATCH_WEIGHT

    anchor_malware = set(m.lower() for m in anchor_iocs.get("malware_family_names", []))
    candidate_malware = set(m.lower() for m in candidate_iocs.get("malware_family_names", []))
    if anchor_malware & candidate_malware:
        score += MALWARE_FAMILY_MATCH_WEIGHT

    anchor_ips = set(anchor_iocs.get("ips", []))
    candidate_ips = set(candidate_iocs.get("ips", []))
    if anchor_ips & candidate_ips:
        score += IOC_IP_MATCH_WEIGHT

    anchor_domains = set(anchor_iocs.get("domains", []))
    candidate_domains = set(candidate_iocs.get("domains", []))
    if anchor_domains & candidate_domains:
        score += IOC_DOMAIN_MATCH_WEIGHT

    anchor_hashes = set(
        anchor_iocs.get("hashes_sha256", [])
        + anchor_iocs.get("hashes_sha1", [])
        + anchor_iocs.get("hashes_md5", [])
    )
    candidate_hashes = set(
        candidate_iocs.get("hashes_sha256", [])
        + candidate_iocs.get("hashes_sha1", [])
        + candidate_iocs.get("hashes_md5", [])
    )
    if anchor_hashes & candidate_hashes:
        score += IOC_HASH_MATCH_WEIGHT

    return round(score, 2)


def correlate_events(
    anchor_event: dict,
    candidate_events: list[dict],
) -> CorrelatedEventGroup:
    anchor_id = anchor_event.get("event_id", "unknown")
    vendor = anchor_event.get("vendor", "unknown")
    event_type = anchor_event.get("event_type", "unknown")
    severity = anchor_event.get("severity", "unknown")
    anchor_ts = anchor_event.get("timestamp", datetime.now(timezone.utc).isoformat())

    correlation_id = _generate_correlation_id(anchor_id, vendor, event_type)

    group = CorrelatedEventGroup(
        correlation_id=correlation_id,
        anchor_event_id=anchor_id,
        shared_vendor=vendor,
        shared_event_type=event_type,
        shared_severity=severity,
        first_seen=anchor_ts,
        last_seen=anchor_ts,
        event_count=1,
    )

    total_score = 0.0

    for candidate in candidate_events:
        if len(group.correlated_event_ids) >= MAX_CORRELATED_EVENTS:
            break

        candidate_id = candidate.get("event_id")
        if not candidate_id or candidate_id == anchor_id:
            continue

        candidate_ts = candidate.get("timestamp", "")
        if not _within_correlation_window(anchor_ts, candidate_ts):
            continue

        pair_score = _score_event_pair(anchor_event, candidate)
        if pair_score < CORRELATION_SCORE_THRESHOLD:
            continue

        group.correlated_event_ids.append(candidate_id)
        total_score += pair_score
        group.event_count += 1

        if _parse_timestamp(candidate_ts) < _parse_timestamp(group.first_seen):
            group.first_seen = candidate_ts
        if _parse_timestamp(candidate_ts) > _parse_timestamp(group.last_seen):
            group.last_seen = candidate_ts

    group.correlation_score = round(total_score, 2)

    logger.info(
        "Correlated event_id=%s with %d events score=%.2f",
        anchor_id,
        len(group.correlated_event_ids),
        group.correlation_score,
    )

    return group


def correlated_group_to_dict(group: CorrelatedEventGroup) -> dict:
    return {
        "correlation_id": group.correlation_id,
        "anchor_event_id": group.anchor_event_id,
        "correlated_event_ids": group.correlated_event_ids,
        "shared_vendor": group.shared_vendor,
        "shared_event_type": group.shared_event_type,
        "shared_severity": group.shared_severity,
        "correlation_score": group.correlation_score,
        "first_seen": group.first_seen,
        "last_seen": group.last_seen,
        "event_count": group.event_count,
    }
