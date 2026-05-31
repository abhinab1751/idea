import re
from dataclasses import dataclass


@dataclass
class ThreatClassification:
    primary_type: str
    secondary_types: list[str]
    attack_vector: str
    target_asset_class: str
    confidence: float


THREAT_TAXONOMY: dict[str, list[str]] = {
    "ransomware": [
        "ransomware", "ransom demand", "file encryption", "decrypt", "lockbit",
        "blackcat", "alphv", "cl0p", "clop", "revil", "conti", "hive",
        "darkside", "ryuk", "maze", "sodinokibi", "akira", "play ransomware",
    ],
    "data_breach": [
        "data breach", "data leak", "database exposed", "leaked records",
        "exfiltrated", "stolen data", "unauthorized access", "data dump",
        "sensitive data exposed", "personal data", "pii exposed",
    ],
    "supply_chain": [
        "supply chain", "third-party compromise", "vendor compromise",
        "malicious package", "dependency confusion", "typosquatting",
        "build pipeline", "ci/cd compromise", "software update poisoned",
        "solarwinds", "xz utils", "polyfill",
    ],
    "phishing": [
        "phishing", "spear phishing", "whaling", "credential harvesting",
        "fake login", "email lure", "business email compromise", "bec",
        "vishing", "smishing", "pretexting",
    ],
    "ddos": [
        "ddos", "distributed denial", "denial of service", "volumetric attack",
        "syn flood", "udp flood", "amplification attack", "botnet attack",
        "service disruption", "outage caused by attack",
    ],
    "zero_day": [
        "zero-day", "0-day", "zero day", "unpatched", "actively exploited",
        "exploited in the wild", "no patch available", "patch tuesday bypass",
    ],
    "malware": [
        "malware", "trojan", "backdoor", "rootkit", "spyware", "worm",
        "botnet", "infostealer", "stealer", "keylogger", "dropper",
        "loader", "implant", "rat ", "remote access trojan",
    ],
    "credential_theft": [
        "credential stuffing", "password spray", "brute force", "stolen credentials",
        "account takeover", "ato", "session hijacking", "token theft",
        "oauth abuse", "api key leak",
    ],
    "vulnerability": [
        "vulnerability", "cve-", "security flaw", "remote code execution",
        "rce", "privilege escalation", "lpe", "path traversal", "sql injection",
        "sqli", "xss", "cross-site scripting", "ssrf", "xml injection",
        "deserialization", "buffer overflow", "memory corruption",
    ],
    "apt": [
        "apt", "nation state", "advanced persistent threat", "state-sponsored",
        "lazarus group", "apt28", "apt29", "cozy bear", "fancy bear",
        "volt typhoon", "salt typhoon", "turla", "sandworm", "kimsuky",
    ],
    "insider_threat": [
        "insider threat", "disgruntled employee", "rogue employee",
        "insider attack", "privileged abuse", "data theft by employee",
    ],
    "misconfiguration": [
        "misconfiguration", "misconfigured", "exposed bucket", "open port",
        "public database", "default credentials", "weak password",
        "unprotected endpoint", "no authentication",
    ],
    "web_attack": [
        "web shell", "defacement", "web skimmer", "magecart", "formjacking",
        "watering hole", "drive-by download", "malvertising",
    ],
    "cryptojacking": [
        "cryptojacking", "cryptominer", "coin miner", "xmrig",
        "unauthorized mining", "crypto mining malware",
    ],
}

ATTACK_VECTOR_PATTERNS: dict[str, list[str]] = {
    "network": ["network", "remote", "internet-facing", "exposed port", "firewall bypass", "vpn"],
    "email": ["email", "phishing", "attachment", "malicious link", "bec"],
    "web": ["web", "browser", "http", "https", "web application", "api endpoint"],
    "endpoint": ["endpoint", "workstation", "laptop", "desktop", "agent", "edr bypass"],
    "supply_chain": ["supply chain", "package", "dependency", "build", "ci/cd"],
    "physical": ["physical", "usb", "removable media", "air gap"],
    "cloud": ["cloud", "s3 bucket", "blob storage", "cloud console", "iam", "saas"],
    "insider": ["insider", "employee", "privileged user", "admin abuse"],
}

TARGET_ASSET_CLASS_PATTERNS: dict[str, list[str]] = {
    "cloud_infrastructure": ["aws", "azure", "gcp", "cloud", "s3", "ec2", "lambda", "kubernetes", "docker"],
    "identity_and_access": ["okta", "active directory", "ldap", "sso", "oauth", "iam", "auth"],
    "network_devices": ["router", "firewall", "switch", "vpn", "f5", "cisco", "fortinet", "palo alto"],
    "web_applications": ["web app", "api", "web server", "nginx", "apache", "wordpress"],
    "databases": ["database", "sql", "mongodb", "mysql", "postgres", "oracle", "redis"],
    "endpoints": ["endpoint", "workstation", "windows", "macos", "linux"],
    "payment_systems": ["payment", "stripe", "paypal", "pos", "credit card", "financial"],
    "email_systems": ["exchange", "outlook", "email", "smtp", "mail server"],
    "operational_technology": ["ot", "ics", "scada", "plc", "industrial", "critical infrastructure"],
    "data_storage": ["backup", "storage", "nas", "data lake", "data warehouse", "snowflake"],
}


def detect_primary_threat_type(cleaned_text: str) -> tuple[str, float]:
    scores: dict[str, int] = {}

    for threat_type, keywords in THREAT_TAXONOMY.items():
        match_count = 0
        for keyword in keywords:
            if re.search(r"\b" + re.escape(keyword) + r"\b", cleaned_text):
                match_count += 1
        if match_count > 0:
            scores[threat_type] = match_count

    if not scores:
        return "general_threat", 0.1

    primary = max(scores, key=lambda k: scores[k])
    total_matches = sum(scores.values())
    confidence = round(min(scores[primary] / max(total_matches, 1) + 0.2, 1.0), 2)

    return primary, confidence


def detect_secondary_threat_types(cleaned_text: str, primary_type: str) -> list[str]:
    secondary: list[str] = []

    for threat_type, keywords in THREAT_TAXONOMY.items():
        if threat_type == primary_type:
            continue
        for keyword in keywords:
            if re.search(r"\b" + re.escape(keyword) + r"\b", cleaned_text):
                secondary.append(threat_type)
                break

    return secondary[:3]


def detect_attack_vector(cleaned_text: str) -> str:
    for vector, keywords in ATTACK_VECTOR_PATTERNS.items():
        for keyword in keywords:
            if re.search(r"\b" + re.escape(keyword) + r"\b", cleaned_text):
                return vector
    return "unknown"


def detect_target_asset_class(cleaned_text: str) -> str:
    for asset_class, keywords in TARGET_ASSET_CLASS_PATTERNS.items():
        for keyword in keywords:
            if re.search(r"\b" + re.escape(keyword) + r"\b", cleaned_text):
                return asset_class
    return "general"


def classify_threat(cleaned_text: str) -> ThreatClassification:
    primary_type, confidence = detect_primary_threat_type(cleaned_text)
    secondary_types = detect_secondary_threat_types(cleaned_text, primary_type)
    attack_vector = detect_attack_vector(cleaned_text)
    target_asset_class = detect_target_asset_class(cleaned_text)

    return ThreatClassification(
        primary_type=primary_type,
        secondary_types=secondary_types,
        attack_vector=attack_vector,
        target_asset_class=target_asset_class,
        confidence=confidence,
    )
