from pydantic import BaseModel
from typing import Optional


class VendorProfile(BaseModel):
    vendor_id: str
    vendor_name: str
    normalized_name: str
    domain: Optional[str] = None
    industry: Optional[str] = None
    criticality: str = "medium"
    tags: list[str] = []
    aliases: list[str] = []


VENDOR_REGISTRY: dict[str, VendorProfile] = {
    "aws": VendorProfile(
        vendor_id="aws",
        vendor_name="Amazon Web Services",
        normalized_name="aws",
        domain="aws.amazon.com",
        industry="cloud",
        criticality="critical",
        tags=["cloud", "infrastructure"],
        aliases=["amazon web services", "amazon aws"],
    ),
    "azure": VendorProfile(
        vendor_id="azure",
        vendor_name="Microsoft Azure",
        normalized_name="azure",
        domain="azure.microsoft.com",
        industry="cloud",
        criticality="critical",
        tags=["cloud", "infrastructure"],
        aliases=["microsoft azure", "azure cloud"],
    ),
    "gcp": VendorProfile(
        vendor_id="gcp",
        vendor_name="Google Cloud Platform",
        normalized_name="gcp",
        domain="cloud.google.com",
        industry="cloud",
        criticality="critical",
        tags=["cloud", "infrastructure"],
        aliases=["google cloud", "google cloud platform"],
    ),
    "okta": VendorProfile(
        vendor_id="okta",
        vendor_name="Okta",
        normalized_name="okta",
        domain="okta.com",
        industry="authentication",
        criticality="critical",
        tags=["auth", "identity"],
        aliases=["okta inc"],
    ),
    "cloudflare": VendorProfile(
        vendor_id="cloudflare",
        vendor_name="Cloudflare",
        normalized_name="cloudflare",
        domain="cloudflare.com",
        industry="network",
        criticality="high",
        tags=["cdn", "network", "security"],
        aliases=[],
    ),
    "stripe": VendorProfile(
        vendor_id="stripe",
        vendor_name="Stripe",
        normalized_name="stripe",
        domain="stripe.com",
        industry="payments",
        criticality="critical",
        tags=["payments", "fintech"],
        aliases=[],
    ),
    "twilio": VendorProfile(
        vendor_id="twilio",
        vendor_name="Twilio",
        normalized_name="twilio",
        domain="twilio.com",
        industry="communications",
        criticality="high",
        tags=["sms", "communications", "api"],
        aliases=[],
    ),
    "salesforce": VendorProfile(
        vendor_id="salesforce",
        vendor_name="Salesforce",
        normalized_name="salesforce",
        domain="salesforce.com",
        industry="saas",
        criticality="high",
        tags=["crm", "saas"],
        aliases=["sfdc"],
    ),
    "github": VendorProfile(
        vendor_id="github",
        vendor_name="GitHub",
        normalized_name="github",
        domain="github.com",
        industry="devtools",
        criticality="high",
        tags=["scm", "devtools", "ci"],
        aliases=["github inc"],
    ),
    "crowdstrike": VendorProfile(
        vendor_id="crowdstrike",
        vendor_name="CrowdStrike",
        normalized_name="crowdstrike",
        domain="crowdstrike.com",
        industry="security",
        criticality="critical",
        tags=["edr", "security", "endpoint"],
        aliases=[],
    ),
}


def lookup_vendor(name: str) -> Optional[VendorProfile]:
    key = name.strip().lower()
    if key in VENDOR_REGISTRY:
        return VENDOR_REGISTRY[key]
    for profile in VENDOR_REGISTRY.values():
        if key in [a.lower() for a in profile.aliases]:
            return profile
    return None


def get_all_vendor_ids() -> list[str]:
    return list(VENDOR_REGISTRY.keys())


def get_vendor_by_domain(domain: str) -> Optional[VendorProfile]:
    domain = domain.strip().lower()
    for profile in VENDOR_REGISTRY.values():
        if profile.domain and domain in profile.domain.lower():
            return profile
    return None


def get_vendors_by_industry(industry: str) -> list[VendorProfile]:
    return [
        p for p in VENDOR_REGISTRY.values()
        if p.industry and p.industry.lower() == industry.strip().lower()
    ]


def get_critical_vendors() -> list[VendorProfile]:
    return [p for p in VENDOR_REGISTRY.values() if p.criticality == "critical"]