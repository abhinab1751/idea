from app.api.kafka_consumers.vendor_intelligence.vendor_registry import (
    VendorProfile,
    lookup_vendor,
    get_vendor_by_domain,
)
from app.api.kafka_consumers.app_logging.logger import get_logger
from typing import Dict, List, Optional

logger = get_logger(__name__)

KEYWORD_VENDOR_MAP: dict[str, str] = {
    "aws": "aws",
    "amazon web services": "aws",
    "s3": "aws",
    "ec2": "aws",
    "lambda": "aws",
    "azure": "azure",
    "microsoft azure": "azure",
    "active directory": "azure",
    "entra": "azure",
    "google cloud": "gcp",
    "gcp": "gcp",
    "bigquery": "gcp",
    "okta": "okta",
    "single sign-on": "okta",
    "sso": "okta",
    "cloudflare": "cloudflare",
    "stripe": "stripe",
    "payment gateway": "stripe",
    "twilio": "twilio",
    "salesforce": "salesforce",
    "sfdc": "salesforce",
    "github": "github",
    "crowdstrike": "crowdstrike",
    "falcon": "crowdstrike",
}


def map_vendor_from_text(text: str) -> Optional[VendorProfile]:
    if not text:
        return None
    lower_text = text.strip().lower()
    for keyword, vendor_id in KEYWORD_VENDOR_MAP.items():
        if keyword in lower_text:
            return lookup_vendor(vendor_id)
    return None


def map_vendor_from_domain(domain: str) -> Optional[VendorProfile]:
    if not domain:
        return None
    return get_vendor_by_domain(domain)


def map_vendor_from_event(event: dict) -> Optional[VendorProfile]:
    raw = event.get("_raw", {})

    for field in ("title", "description", "content", "summary", "vulnerability_name", "short_description"):
        text = raw.get(field, "")
        if text:
            profile = map_vendor_from_text(text)
            if profile:
                logger.debug(f"vendor mapped from field {field}: {profile.vendor_id}")
                return profile

    vendor_hint = event.get("vendor", "")
    if vendor_hint and vendor_hint != "unknown":
        profile = lookup_vendor(vendor_hint)
        if profile:
            return profile

    source_url = event.get("source", "")
    if source_url:
        domain = extract_domain_from_url(source_url)
        if domain:
            profile = map_vendor_from_domain(domain)
            if profile:
                return profile

    vendor_project = raw.get("vendor_project", "")
    if vendor_project:
        profile = lookup_vendor(vendor_project)
        if profile:
            return profile

    return None


def extract_domain_from_url(url: str) -> str:
    try:
        from urllib.parse import urlparse
        parsed = urlparse(url)
        hostname = parsed.hostname or ""
        return hostname.replace("www.", "").lower()
    except Exception:
        return ""


def build_vendor_context(event: dict) -> dict:
    profile = map_vendor_from_event(event)
    if profile:
        return {
            "vendor_id": profile.vendor_id,
            "vendor_name": profile.vendor_name,
            "normalized_name": profile.normalized_name,
            "domain": profile.domain,
            "industry": profile.industry,
            "criticality": profile.criticality,
            "tags": profile.tags,
        }
    raw_vendor = event.get("vendor", "unknown")
    return {
        "vendor_id": raw_vendor,
        "vendor_name": raw_vendor,
        "normalized_name": raw_vendor,
        "domain": None,
        "industry": None,
        "criticality": "unknown",
        "tags": [],
    }


from typing import Optional