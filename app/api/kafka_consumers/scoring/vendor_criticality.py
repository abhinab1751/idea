VENDOR_CRITICALITY_MAP = {
    "cloudserve": 1.0,
    "authprovider": 0.95,
    "paymentapi": 0.95,
    "fraudsystem": 0.90,
    "aws": 1.0,
    "azure": 1.0,
    "gcp": 1.0,
    "cloudflare": 0.90,
    "okta": 0.95,
    "auth0": 0.90,
    "stripe": 0.95,
    "twilio": 0.75,
    "sendgrid": 0.65,
    "github": 0.85,
    "gitlab": 0.85,
    "jira": 0.60,
    "salesforce": 0.80,
    "snowflake": 0.85,
    "datadog": 0.70,
    "pagerduty": 0.70,
    "splunk": 0.75,
    "crowdstrike": 0.80,
    "sentinelone": 0.80,
    "zscaler": 0.85,
    "akamai": 0.85,
}

DEFAULT_CRITICALITY_WEIGHT = 0.40

VENDOR_CATEGORY_MAP = {
    "cloud": 1.0,
    "auth": 0.95,
    "payment": 0.95,
    "identity": 0.90,
    "security": 0.80,
    "data": 0.80,
    "devops": 0.75,
    "communication": 0.65,
    "analytics": 0.60,
    "crm": 0.60,
}


def get_vendor_criticality_weight(vendor: str) -> float:
    if not vendor:
        return DEFAULT_CRITICALITY_WEIGHT

    normalized = vendor.strip().lower().replace(" ", "").replace("-", "").replace("_", "")
    direct_match = VENDOR_CRITICALITY_MAP.get(normalized)
    if direct_match is not None:
        return direct_match

    for category_keyword, weight in VENDOR_CATEGORY_MAP.items():
        if category_keyword in normalized:
            return weight

    return DEFAULT_CRITICALITY_WEIGHT


def classify_vendor_tier(vendor: str) -> str:
    weight = get_vendor_criticality_weight(vendor)
    if weight >= 0.90:
        return "TIER_1_CRITICAL"
    if weight >= 0.75:
        return "TIER_2_HIGH"
    if weight >= 0.55:
        return "TIER_3_MEDIUM"
    return "TIER_4_LOW"
