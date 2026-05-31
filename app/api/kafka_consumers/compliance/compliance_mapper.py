from app.api.kafka_consumers.app_logging.logger import get_logger

logger = get_logger(__name__)

SEVERITY_TO_COMPLIANCE_IMPACT: dict[str, str] = {
    "critical": "immediate_action_required",
    "high": "urgent_review_required",
    "medium": "scheduled_review_required",
    "low": "monitoring_required",
    "unknown": "assessment_required",
}

EVENT_TYPE_TO_FRAMEWORKS: dict[str, list[str]] = {
    "cve": ["PCI-DSS", "ISO-27001", "NIST-CSF", "SOC2"],
    "cisa_kev": ["PCI-DSS", "NIST-CSF", "CISA-KEV", "ISO-27001"],
    "ransomware": ["PCI-DSS", "ISO-27001", "NIST-CSF", "RBI-ITRF"],
    "phishing": ["PCI-DSS", "ISO-27001", "NIST-CSF", "GDPR"],
    "data_breach": ["GDPR", "PCI-DSS", "ISO-27001", "RBI-ITRF", "SOC2"],
    "supply_chain": ["NIST-CSF", "ISO-27001", "PCI-DSS", "RBI-ITRF"],
    "otx_pulse": ["ISO-27001", "NIST-CSF"],
    "abuseipdb": ["ISO-27001", "NIST-CSF", "PCI-DSS"],
    "news": ["ISO-27001"],
    "vendor_news": ["ISO-27001", "RBI-ITRF"],
    "rss": ["ISO-27001"],
    "unknown": ["ISO-27001"],
}

INDUSTRY_TO_REGULATIONS: dict[str, list[str]] = {
    "cloud": ["ISO-27001", "SOC2", "NIST-CSF", "PCI-DSS"],
    "payments": ["PCI-DSS", "RBI-ITRF", "ISO-27001", "GDPR"],
    "authentication": ["ISO-27001", "NIST-CSF", "SOC2", "GDPR"],
    "saas": ["SOC2", "ISO-27001", "GDPR"],
    "security": ["ISO-27001", "NIST-CSF", "SOC2"],
    "network": ["ISO-27001", "NIST-CSF", "PCI-DSS"],
    "communications": ["GDPR", "ISO-27001", "SOC2"],
    "devtools": ["ISO-27001", "SOC2", "NIST-CSF"],
    "fintech": ["PCI-DSS", "RBI-ITRF", "GDPR", "ISO-27001"],
}

CRITICALITY_TO_RISK_LEVEL: dict[str, str] = {
    "critical": "systemic_risk",
    "high": "significant_risk",
    "medium": "moderate_risk",
    "low": "low_risk",
    "unknown": "undetermined_risk",
}


def map_compliance_frameworks(event_type: str) -> list[str]:
    return EVENT_TYPE_TO_FRAMEWORKS.get((event_type or "").lower(), EVENT_TYPE_TO_FRAMEWORKS["unknown"])


def map_industry_regulations(industry: str) -> list[str]:
    if not industry:
        return []
    return INDUSTRY_TO_REGULATIONS.get((industry or "").lower(), [])


def map_compliance_impact(severity: str) -> str:
    return SEVERITY_TO_COMPLIANCE_IMPACT.get((severity or "").lower(), "assessment_required")


def map_vendor_risk_level(criticality: str) -> str:
    return CRITICALITY_TO_RISK_LEVEL.get((criticality or "").lower(), "undetermined_risk")


def build_compliance_context(event: dict, vendor_context: dict) -> dict:
    event_type = event.get("event_type", "unknown")
    severity = event.get("severity", "unknown")
    industry = vendor_context.get("industry") or ""
    criticality = vendor_context.get("criticality", "unknown")

    frameworks = map_compliance_frameworks(event_type)
    regulations = map_industry_regulations(industry)

    merged_frameworks = sorted(set(frameworks + regulations))

    return {
        "frameworks": merged_frameworks,
        "compliance_impact": map_compliance_impact(severity),
        "vendor_risk_level": map_vendor_risk_level(criticality),
        "requires_immediate_action": severity in ("critical", "high"),
        "regulatory_scope": regulations,
    }