from app.api.kafka_consumers.app_logging.logger import get_logger

logger = get_logger(__name__)

SEVERITY_ORDER = {"critical": 4, "high": 3, "medium": 2, "low": 1, "unknown": 0}


def cluster_by_vendor(events: list[dict]) -> dict[str, list[dict]]:
    clusters: dict[str, list[dict]] = {}
    for event in events:
        vendor = event.get("vendor", "unknown")
        if vendor not in clusters:
            clusters[vendor] = []
        clusters[vendor].append(event)
    return clusters


def cluster_by_event_type(events: list[dict]) -> dict[str, list[dict]]:
    clusters: dict[str, list[dict]] = {}
    for event in events:
        event_type = event.get("event_type", "unknown")
        if event_type not in clusters:
            clusters[event_type] = []
        clusters[event_type].append(event)
    return clusters


def cluster_by_severity(events: list[dict]) -> dict[str, list[dict]]:
    clusters: dict[str, list[dict]] = {}
    for event in events:
        severity = event.get("severity", "unknown")
        if severity not in clusters:
            clusters[severity] = []
        clusters[severity].append(event)
    return clusters


def get_cluster_severity_score(cluster: list[dict]) -> float:
    if not cluster:
        return 0.0
    total = sum(SEVERITY_ORDER.get(e.get("severity", "unknown"), 0) for e in cluster)
    return round(total / len(cluster), 4)


def get_cluster_avg_risk_score(cluster: list[dict]) -> float:
    if not cluster:
        return 0.0
    total = sum(float(e.get("risk_score", 0)) for e in cluster)
    return round(total / len(cluster), 4)


def rank_clusters_by_risk(clusters: dict[str, list[dict]]) -> list[dict]:
    ranked = []
    for key, events in clusters.items():
        ranked.append({
            "cluster_key": key,
            "event_count": len(events),
            "avg_risk_score": get_cluster_avg_risk_score(events),
            "avg_severity_score": get_cluster_severity_score(events),
            "event_ids": [e.get("event_id") for e in events],
        })
    ranked.sort(key=lambda x: (x["avg_severity_score"], x["avg_risk_score"]), reverse=True)
    return ranked


def build_threat_clusters(events: list[dict]) -> dict:
    if not events:
        return {}

    by_vendor = cluster_by_vendor(events)
    by_event_type = cluster_by_event_type(events)
    by_severity = cluster_by_severity(events)

    return {
        "by_vendor": rank_clusters_by_risk(by_vendor),
        "by_event_type": rank_clusters_by_risk(by_event_type),
        "by_severity": rank_clusters_by_risk(by_severity),
        "total_events": len(events),
    }


def identify_high_risk_clusters(events: list[dict], risk_threshold: float = 7.0) -> list[dict]:
    by_vendor = cluster_by_vendor(events)
    ranked = rank_clusters_by_risk(by_vendor)
    return [c for c in ranked if c["avg_risk_score"] >= risk_threshold]