from app.api.kafka_consumers.app_logging.logger import get_logger

logger = get_logger(__name__)

BUSINESS_IMPACT_CATEGORY_THRESHOLDS = {
    "CRITICAL": 8.0,
    "HIGH": 6.0,
    "MEDIUM": 4.0,
    "LOW": 0.0,
}

SEVERITY_MULTIPLIER: dict[str, float] = {
    "critical": 1.5,
    "high": 1.25,
    "medium": 1.0,
    "low": 0.75,
    "unknown": 0.5,
}

CRITICALITY_MULTIPLIER: dict[str, float] = {
    "critical": 1.5,
    "high": 1.25,
    "medium": 1.0,
    "low": 0.75,
    "unknown": 0.5,
}

VENDOR_TIER_MULTIPLIER: dict[str, float] = {
    "tier_1": 1.5,
    "tier_2": 1.25,
    "tier_3": 1.0,
    "tier_4": 0.75,
    "unknown": 0.5,
}

INDUSTRY_IMPACT_WEIGHT: dict[str, float] = {
    "payments": 1.5,
    "authentication": 1.4,
    "cloud": 1.3,
    "fintech": 1.3,
    "banking": 1.5,
    "network": 1.2,
    "saas": 1.1,
    "security": 1.2,
    "communications": 1.1,
    "devtools": 1.0,
    "unknown": 1.0,
}

COMPLIANCE_RISK_WEIGHT: float = 1.25


def calculate_business_impact_score(
    risk_score: float,
    severity: str,
    vendor_criticality: str,
    vendor_tier: str = "unknown",
    industry: str = "unknown",
    compliance_risk: bool = False,
) -> float:
    base_score = min(float(risk_score), 10.0)

    severity_mult = SEVERITY_MULTIPLIER.get((severity or "").lower(), 0.5)
    criticality_mult = CRITICALITY_MULTIPLIER.get((vendor_criticality or "").lower(), 0.5)
    tier_mult = VENDOR_TIER_MULTIPLIER.get((vendor_tier  or "").lower(), 0.5)
    industry_weight = INDUSTRY_IMPACT_WEIGHT.get((industry or "").lower(), 1.0)

    score = base_score * severity_mult * criticality_mult * tier_mult * industry_weight

    if compliance_risk:
        score *= COMPLIANCE_RISK_WEIGHT

    final_score = round(min(score, 10.0), 4)
    logger.debug(
        f"business_impact_score calculated: {final_score} "
        f"[risk={risk_score} sev={severity} crit={vendor_criticality} "
        f"tier={vendor_tier} industry={industry} compliance={compliance_risk}]"
    )
    return final_score


def categorize_business_impact(business_impact_score: float) -> str:
    for category, threshold in BUSINESS_IMPACT_CATEGORY_THRESHOLDS.items():
        if business_impact_score >= threshold:
            return category
    return "LOW"


def build_business_impact_context(
    risk_score: float,
    severity: str,
    vendor_context: dict,
    compliance_risk: bool = False,
) -> dict:
    vendor_criticality = vendor_context.get("criticality", "unknown")
    vendor_tier = vendor_context.get("vendor_tier", "unknown")
    industry = vendor_context.get("industry", "unknown")

    score = calculate_business_impact_score(
        risk_score=risk_score,
        severity=severity,
        vendor_criticality=vendor_criticality,
        vendor_tier=vendor_tier,
        industry=industry,
        compliance_risk=compliance_risk,
    )

    category = categorize_business_impact(score)

    return {
        "business_impact_score": score,
        "business_impact_category": category,
        "requires_escalation": category in ("CRITICAL", "HIGH"),
        "compliance_amplified": compliance_risk,
        "contributing_factors": {
            "risk_score": risk_score,
            "severity": severity,
            "vendor_criticality": vendor_criticality,
            "vendor_tier": vendor_tier,
            "industry": industry,
        },
    }