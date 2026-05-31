import re
import uuid
from datetime import datetime, timezone
from typing import Optional

VENDOR_PATTERNS: dict[str, list[str]] = {
    "aws": ["aws", "amazon web services", "amazon s3", "amazon ec2", "amazon rds", "amazon lambda"],
    "azure": ["azure", "microsoft azure", "azure ad", "azure active directory"],
    "gcp": ["gcp", "google cloud", "google cloud platform", "google kubernetes engine", "gke"],
    "cloudflare": ["cloudflare"],
    "okta": ["okta"],
    "crowdstrike": ["crowdstrike"],
    "palo_alto": ["palo alto", "paloalto", "pan-os", "prisma"],
    "fortinet": ["fortinet", "fortigate", "fortios"],
    "cisco": ["cisco", "webex", "meraki"],
    "github": ["github", "github actions"],
    "gitlab": ["gitlab"],
    "atlassian": ["atlassian", "jira", "confluence", "bitbucket"],
    "salesforce": ["salesforce", "salesforce crm"],
    "servicenow": ["servicenow"],
    "twilio": ["twilio"],
    "stripe": ["stripe"],
    "paypal": ["paypal"],
    "splunk": ["splunk"],
    "datadog": ["datadog"],
    "elastic": ["elastic", "elasticsearch", "kibana"],
    "mongodb": ["mongodb", "atlas"],
    "snowflake": ["snowflake"],
    "zscaler": ["zscaler"],
    "sentinelone": ["sentinelone"],
    "vmware": ["vmware", "vsphere", "vcenter", "esxi"],
    "ivanti": ["ivanti", "pulse secure"],
    "progress": ["progress software", "moveit", "whatsup gold"],
    "citrix": ["citrix", "netscaler"],
    "f5": ["f5", "big-ip"],
    "solarwinds": ["solarwinds"],
    "exchange": ["microsoft exchange", "exchange server"],
    "sharepoint": ["sharepoint"],
    "wordpress": ["wordpress"],
    "apache": ["apache", "apache httpd", "apache tomcat", "log4j", "log4shell"],
    "nginx": ["nginx"],
    "openssl": ["openssl"],
    "linux": ["linux kernel", "ubuntu", "debian", "red hat", "rhel", "centos"],
    "docker": ["docker", "docker hub"],
    "kubernetes": ["kubernetes", "k8s"],
}

THREAT_TYPE_PATTERNS: dict[str, list[str]] = {
    "ransomware": ["ransomware", "ransom", "encrypted files", "lockbit", "blackcat", "cl0p", "revil", "conti"],
    "data_breach": ["data breach", "data leak", "exposed data", "leaked database", "unauthorized access", "exfiltrated"],
    "supply_chain": ["supply chain", "third-party", "vendor compromise", "dependency attack", "malicious package"],
    "phishing": ["phishing", "spear phishing", "credential harvesting", "fake login", "email attack"],
    "ddos": ["ddos", "denial of service", "dos attack", "volumetric attack", "flood attack"],
    "zero_day": ["zero-day", "0-day", "zero day", "unpatched vulnerability", "cve-"],
    "malware": ["malware", "trojan", "backdoor", "rootkit", "spyware", "worm", "botnet"],
    "credential_theft": ["credential", "password spray", "brute force", "stolen credentials", "account takeover"],
    "vulnerability": ["vulnerability", "cve", "patch", "exploit", "remote code execution", "rce", "privilege escalation"],
    "apt": ["apt", "nation state", "advanced persistent threat", "state-sponsored", "lazarus", "apt28", "apt29"],
    "insider_threat": ["insider threat", "disgruntled employee", "insider attack"],
    "misconfiguration": ["misconfiguration", "misconfigured", "exposed bucket", "open port", "public database"],
}

SEVERITY_KEYWORD_MAP: dict[str, list[str]] = {
    "critical": ["critical", "actively exploited", "mass exploitation", "widespread", "emergency patch", "zero-day", "ransomware"],
    "high": ["high", "rce", "remote code execution", "privilege escalation", "data breach", "unauthorized access", "apt"],
    "medium": ["medium", "vulnerability", "cve", "phishing", "malware", "ddos", "credential"],
    "low": ["low", "misconfiguration", "informational", "advisory", "patch available"],
}


def clean_text(raw_text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw_text)
    text = re.sub(r"http\S+|www\.\S+", " ", text)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\w\s\-.,:()/]", " ", text)
    return text.strip().lower()


def extract_vendor(cleaned_text: str) -> str:
    for canonical_name, aliases in VENDOR_PATTERNS.items():
        for alias in aliases:
            if re.search(r"\b" + re.escape(alias) + r"\b", cleaned_text):
                return canonical_name
    return "unknown"


def classify_threat_type(cleaned_text: str) -> str:
    for threat_type, keywords in THREAT_TYPE_PATTERNS.items():
        for keyword in keywords:
            if re.search(r"\b" + re.escape(keyword) + r"\b", cleaned_text):
                return threat_type
    return "general_threat"


def map_severity(cleaned_text: str) -> str:
    for severity_level, keywords in SEVERITY_KEYWORD_MAP.items():
        for keyword in keywords:
            if re.search(r"\b" + re.escape(keyword) + r"\b", cleaned_text):
                return severity_level
    return "low"


def extract_cve_ids(cleaned_text: str) -> list[str]:
    return re.findall(r"cve-\d{4}-\d{4,7}", cleaned_text)


def parse_raw_event(raw_event: dict) -> Optional[dict]:
    raw_text = raw_event.get("content") or raw_event.get("title") or raw_event.get("description") or ""
    source = raw_event.get("source", "unknown")
    raw_timestamp = raw_event.get("timestamp") or datetime.now(timezone.utc).isoformat()

    if not raw_text.strip():
        return None

    cleaned_text = clean_text(raw_text)
    vendor = extract_vendor(cleaned_text)
    event_type = classify_threat_type(cleaned_text)
    severity = map_severity(cleaned_text)
    cve_ids = extract_cve_ids(cleaned_text)

    intermediate_event = {
        "event_id": raw_event.get("event_id") or str(uuid.uuid4()),
        "vendor": vendor,
        "event_type": event_type,
        "severity": severity,
        "risk_score": 0,
        "confidence_score": 0,
        "source": source,
        "timestamp": raw_timestamp,
        "_meta": {
            "cleaned_text": cleaned_text,
            "cve_ids": cve_ids,
            "raw_source_id": raw_event.get("id", ""),
        },
    }

    return intermediate_event
