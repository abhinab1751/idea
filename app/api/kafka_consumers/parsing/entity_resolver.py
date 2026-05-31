import re
from dataclasses import dataclass


@dataclass
class ResolvedEntity:
    canonical_vendor: str
    canonical_vendor_display: str
    vendor_category: str
    vendor_criticality_tier: int
    aliases_matched: list[str]
    resolved_cves: list[str]
    resolved_threat_actors: list[str]
    resolved_malware_families: list[str]
    confidence: float


VENDOR_ALIAS_MAP: dict[str, dict] = {
    "aws": {
        "display": "Amazon Web Services",
        "category": "cloud_provider",
        "criticality_tier": 1,
        "aliases": [
            "aws", "amazon web services", "amazon s3", "amazon ec2",
            "amazon rds", "amazon lambda", "amazon cloudfront",
            "amazon route53", "aws iam", "amazon eks", "amazon ecs",
        ],
    },
    "azure": {
        "display": "Microsoft Azure",
        "category": "cloud_provider",
        "criticality_tier": 1,
        "aliases": [
            "azure", "microsoft azure", "azure ad", "azure active directory",
            "azure devops", "azure blob", "azure functions", "azure aks",
            "microsoft entra", "entra id",
        ],
    },
    "gcp": {
        "display": "Google Cloud Platform",
        "category": "cloud_provider",
        "criticality_tier": 1,
        "aliases": [
            "gcp", "google cloud", "google cloud platform", "gke",
            "google kubernetes engine", "google bigquery", "firebase",
            "google compute engine",
        ],
    },
    "cloudflare": {
        "display": "Cloudflare",
        "category": "cdn_security",
        "criticality_tier": 1,
        "aliases": ["cloudflare", "cloudflare workers", "cloudflare zero trust"],
    },
    "okta": {
        "display": "Okta",
        "category": "identity_provider",
        "criticality_tier": 1,
        "aliases": ["okta", "okta identity", "okta workforce", "auth0"],
    },
    "crowdstrike": {
        "display": "CrowdStrike",
        "category": "edr_security",
        "criticality_tier": 1,
        "aliases": ["crowdstrike", "falcon sensor", "crowdstrike falcon"],
    },
    "palo_alto": {
        "display": "Palo Alto Networks",
        "category": "network_security",
        "criticality_tier": 1,
        "aliases": [
            "palo alto", "paloalto", "pan-os", "panos", "prisma",
            "prisma cloud", "cortex xdr", "globalprotect",
        ],
    },
    "fortinet": {
        "display": "Fortinet",
        "category": "network_security",
        "criticality_tier": 1,
        "aliases": [
            "fortinet", "fortigate", "fortios", "fortimanager",
            "fortianalyzer", "fortiweb", "forticlient",
        ],
    },
    "cisco": {
        "display": "Cisco",
        "category": "network_infrastructure",
        "criticality_tier": 1,
        "aliases": [
            "cisco", "cisco ios", "cisco asa", "cisco webex",
            "cisco meraki", "cisco umbrella", "cisco duo",
            "cisco anyconnect", "cisco nexus",
        ],
    },
    "github": {
        "display": "GitHub",
        "category": "devops_platform",
        "criticality_tier": 2,
        "aliases": ["github", "github actions", "github enterprise", "ghes"],
    },
    "gitlab": {
        "display": "GitLab",
        "category": "devops_platform",
        "criticality_tier": 2,
        "aliases": ["gitlab", "gitlab ci", "gitlab runner", "gitlab enterprise"],
    },
    "atlassian": {
        "display": "Atlassian",
        "category": "collaboration_platform",
        "criticality_tier": 2,
        "aliases": [
            "atlassian", "jira", "confluence", "bitbucket",
            "jira service management", "atlassian cloud",
        ],
    },
    "salesforce": {
        "display": "Salesforce",
        "category": "crm_saas",
        "criticality_tier": 2,
        "aliases": ["salesforce", "salesforce crm", "salesforce platform", "heroku"],
    },
    "servicenow": {
        "display": "ServiceNow",
        "category": "itsm_platform",
        "criticality_tier": 2,
        "aliases": ["servicenow", "service now", "servicenow itsm"],
    },
    "twilio": {
        "display": "Twilio",
        "category": "communications_api",
        "criticality_tier": 2,
        "aliases": ["twilio", "twilio sendgrid", "sendgrid", "twilio authy"],
    },
    "stripe": {
        "display": "Stripe",
        "category": "payment_provider",
        "criticality_tier": 1,
        "aliases": ["stripe", "stripe payments", "stripe connect"],
    },
    "paypal": {
        "display": "PayPal",
        "category": "payment_provider",
        "criticality_tier": 1,
        "aliases": ["paypal", "paypal payments", "braintree", "venmo"],
    },
    "splunk": {
        "display": "Splunk",
        "category": "siem_platform",
        "criticality_tier": 2,
        "aliases": ["splunk", "splunk enterprise", "splunk cloud", "splunk siem"],
    },
    "datadog": {
        "display": "Datadog",
        "category": "observability_platform",
        "criticality_tier": 2,
        "aliases": ["datadog", "datadog apm", "datadog logs"],
    },
    "elastic": {
        "display": "Elastic",
        "category": "search_analytics",
        "criticality_tier": 2,
        "aliases": ["elastic", "elasticsearch", "kibana", "logstash", "elastic siem"],
    },
    "mongodb": {
        "display": "MongoDB",
        "category": "database",
        "criticality_tier": 2,
        "aliases": ["mongodb", "mongo", "atlas", "mongodb atlas"],
    },
    "snowflake": {
        "display": "Snowflake",
        "category": "data_warehouse",
        "criticality_tier": 2,
        "aliases": ["snowflake", "snowflake data cloud"],
    },
    "zscaler": {
        "display": "Zscaler",
        "category": "zero_trust_network",
        "criticality_tier": 1,
        "aliases": ["zscaler", "zscaler zia", "zscaler zpa", "zscaler zero trust"],
    },
    "sentinelone": {
        "display": "SentinelOne",
        "category": "edr_security",
        "criticality_tier": 1,
        "aliases": ["sentinelone", "sentinel one", "singularity platform"],
    },
    "vmware": {
        "display": "VMware",
        "category": "virtualization",
        "criticality_tier": 1,
        "aliases": [
            "vmware", "vsphere", "vcenter", "esxi", "vmware esxi",
            "vmware horizon", "vmware workspace one",
        ],
    },
    "ivanti": {
        "display": "Ivanti",
        "category": "endpoint_management",
        "criticality_tier": 1,
        "aliases": [
            "ivanti", "pulse secure", "ivanti connect secure",
            "ivanti policy secure", "mobileiron",
        ],
    },
    "progress": {
        "display": "Progress Software",
        "category": "managed_file_transfer",
        "criticality_tier": 2,
        "aliases": ["progress software", "moveit", "moveit transfer", "whatsup gold"],
    },
    "citrix": {
        "display": "Citrix",
        "category": "remote_access",
        "criticality_tier": 1,
        "aliases": [
            "citrix", "netscaler", "citrix netscaler", "citrix adc",
            "citrix virtual apps", "citrix workspace",
        ],
    },
    "f5": {
        "display": "F5 Networks",
        "category": "application_delivery",
        "criticality_tier": 1,
        "aliases": ["f5", "big-ip", "f5 big-ip", "f5 nginx", "nginx plus"],
    },
    "solarwinds": {
        "display": "SolarWinds",
        "category": "it_management",
        "criticality_tier": 2,
        "aliases": ["solarwinds", "solarwinds orion", "solarwinds serv-u"],
    },
    "exchange": {
        "display": "Microsoft Exchange",
        "category": "email_server",
        "criticality_tier": 1,
        "aliases": [
            "microsoft exchange", "exchange server", "exchange online",
            "owa", "outlook web access",
        ],
    },
    "apache": {
        "display": "Apache Software Foundation",
        "category": "open_source_software",
        "criticality_tier": 2,
        "aliases": [
            "apache", "apache httpd", "apache tomcat", "log4j",
            "log4shell", "apache struts", "apache solr", "apache kafka",
        ],
    },
    "openssl": {
        "display": "OpenSSL",
        "category": "cryptography_library",
        "criticality_tier": 1,
        "aliases": ["openssl", "heartbleed", "openssl vulnerability"],
    },
    "docker": {
        "display": "Docker",
        "category": "container_platform",
        "criticality_tier": 2,
        "aliases": ["docker", "docker hub", "docker desktop", "docker engine"],
    },
    "kubernetes": {
        "display": "Kubernetes",
        "category": "container_orchestration",
        "criticality_tier": 1,
        "aliases": ["kubernetes", "k8s", "kube-apiserver", "kubectl"],
    },
}

CVE_PRODUCT_HINT_MAP: dict[str, str] = {
    "log4j": "apache",
    "exchange": "exchange",
    "big-ip": "f5",
    "fortigate": "fortinet",
    "fortios": "fortinet",
    "pan-os": "palo_alto",
    "vcenter": "vmware",
    "esxi": "vmware",
    "confluence": "atlassian",
    "netscaler": "citrix",
    "moveit": "progress",
    "pulse": "ivanti",
    "connect secure": "ivanti",
}

THREAT_ACTOR_VENDOR_AFFINITY: dict[str, list[str]] = {
    "apt28": ["exchange", "azure", "okta"],
    "apt29": ["solarwinds", "exchange", "azure"],
    "lazarus group": ["exchange", "github", "aws"],
    "volt typhoon": ["cisco", "fortinet", "f5", "vmware"],
    "salt typhoon": ["cisco", "exchange"],
    "scattered spider": ["okta", "azure", "twilio", "cloudflare"],
    "lapsus$": ["okta", "github", "salesforce"],
    "sandworm": ["fortinet", "cisco", "vmware"],
}


def resolve_vendor_from_text(cleaned_text: str) -> tuple[str, list[str], float]:
    matched_aliases: list[str] = []
    vendor_hit_counts: dict[str, int] = {}

    for canonical, meta in VENDOR_ALIAS_MAP.items():
        for alias in meta["aliases"]:
            if re.search(r"\b" + re.escape(alias) + r"\b", cleaned_text, re.IGNORECASE):
                vendor_hit_counts[canonical] = vendor_hit_counts.get(canonical, 0) + 1
                matched_aliases.append(alias)

    if not vendor_hit_counts:
        return "unknown", [], 0.0

    canonical_vendor = max(vendor_hit_counts, key=lambda k: vendor_hit_counts[k])
    total = sum(vendor_hit_counts.values())
    confidence = round(min(vendor_hit_counts[canonical_vendor] / max(total, 1) + 0.25, 1.0), 2)

    return canonical_vendor, matched_aliases, confidence


def apply_cve_product_hint(cves: list[str], cleaned_text: str) -> str:
    for hint_keyword, vendor in CVE_PRODUCT_HINT_MAP.items():
        if re.search(r"\b" + re.escape(hint_keyword) + r"\b", cleaned_text, re.IGNORECASE):
            return vendor
    return ""


def apply_threat_actor_affinity(threat_actors: list[str], current_vendor: str) -> str:
    if current_vendor and current_vendor != "unknown":
        return current_vendor

    for actor in threat_actors:
        affinity_vendors = THREAT_ACTOR_VENDOR_AFFINITY.get(actor.lower(), [])
        if affinity_vendors:
            return affinity_vendors[0]

    return current_vendor


def normalize_cve_list(cves: list[str]) -> list[str]:
    seen: set[str] = set()
    normalized: list[str] = []
    for cve in cves:
        upper = cve.upper().strip()
        if upper not in seen:
            seen.add(upper)
            normalized.append(upper)
    return normalized


def resolve_entities(
    cleaned_text: str,
    cves: list[str],
    threat_actors: list[str],
    malware_families: list[str],
) -> ResolvedEntity:
    canonical_vendor, matched_aliases, confidence = resolve_vendor_from_text(cleaned_text)

    if canonical_vendor == "unknown" and cves:
        hint_vendor = apply_cve_product_hint(cves, cleaned_text)
        if hint_vendor:
            canonical_vendor = hint_vendor
            confidence = 0.5

    canonical_vendor = apply_threat_actor_affinity(threat_actors, canonical_vendor)

    vendor_meta = VENDOR_ALIAS_MAP.get(canonical_vendor, {})

    return ResolvedEntity(
        canonical_vendor=canonical_vendor,
        canonical_vendor_display=vendor_meta.get("display", canonical_vendor),
        vendor_category=vendor_meta.get("category", "unknown"),
        vendor_criticality_tier=vendor_meta.get("criticality_tier", 3),
        aliases_matched=list(set(matched_aliases)),
        resolved_cves=normalize_cve_list(cves),
        resolved_threat_actors=threat_actors,
        resolved_malware_families=malware_families,
        confidence=confidence,
    )


def resolved_entity_to_dict(entity: ResolvedEntity) -> dict:
    return {
        "canonical_vendor": entity.canonical_vendor,
        "canonical_vendor_display": entity.canonical_vendor_display,
        "vendor_category": entity.vendor_category,
        "vendor_criticality_tier": entity.vendor_criticality_tier,
        "aliases_matched": entity.aliases_matched,
        "resolved_cves": entity.resolved_cves,
        "resolved_threat_actors": entity.resolved_threat_actors,
        "resolved_malware_families": entity.resolved_malware_families,
        "confidence": entity.confidence,
    }
