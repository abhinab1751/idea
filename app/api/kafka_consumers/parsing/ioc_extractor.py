import re
from dataclasses import dataclass, field


@dataclass
class IOCBundle:
    cves: list[str] = field(default_factory=list)
    ips: list[str] = field(default_factory=list)
    domains: list[str] = field(default_factory=list)
    hashes_md5: list[str] = field(default_factory=list)
    hashes_sha1: list[str] = field(default_factory=list)
    hashes_sha256: list[str] = field(default_factory=list)
    emails: list[str] = field(default_factory=list)
    urls: list[str] = field(default_factory=list)
    registry_keys: list[str] = field(default_factory=list)
    file_paths: list[str] = field(default_factory=list)
    threat_actor_names: list[str] = field(default_factory=list)
    malware_family_names: list[str] = field(default_factory=list)


CVE_PATTERN = re.compile(r"\bCVE-\d{4}-\d{4,7}\b", re.IGNORECASE)

IPV4_PATTERN = re.compile(
    r"\b(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\b"
)

DOMAIN_PATTERN = re.compile(
    r"\b(?:[a-z0-9](?:[a-z0-9\-]{0,61}[a-z0-9])?\.)+(?:com|net|org|io|gov|edu|mil|int|co|uk|de|ru|cn|info|biz|xyz|top|club|online|site|tech)\b",
    re.IGNORECASE,
)

MD5_PATTERN = re.compile(r"\b[a-fA-F0-9]{32}\b")
SHA1_PATTERN = re.compile(r"\b[a-fA-F0-9]{40}\b")
SHA256_PATTERN = re.compile(r"\b[a-fA-F0-9]{64}\b")

EMAIL_PATTERN = re.compile(r"\b[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}\b")

URL_PATTERN = re.compile(r"https?://[^\s\"'<>]+", re.IGNORECASE)

REGISTRY_KEY_PATTERN = re.compile(
    r"\b(?:HKEY_LOCAL_MACHINE|HKEY_CURRENT_USER|HKLM|HKCU|HKEY_CLASSES_ROOT|HKCR)"
    r"(?:\\[^\s\\,;\"'<>]+)+",
    re.IGNORECASE,
)

FILE_PATH_PATTERN = re.compile(
    r"(?:[A-Z]:\\(?:[^\\\s\"'<>,:;|*?]+\\)*[^\\\s\"'<>,:;|*?]*"
    r"|/(?:[^\s/\"'<>,:;|*?]+/)*[^\s/\"'<>,:;|*?]+)",
    re.IGNORECASE,
)

KNOWN_THREAT_ACTORS: list[str] = [
    "lazarus group", "apt28", "apt29", "apt41", "apt40",
    "cozy bear", "fancy bear", "sandworm", "turla", "kimsuky",
    "volt typhoon", "salt typhoon", "scattered spider", "lapsus$",
    "fin7", "fin8", "ta505", "ta558", "muddywater", "charming kitten",
    "blind eagle", "earth lusca", "darkhotel", "equation group",
]

KNOWN_MALWARE_FAMILIES: list[str] = [
    "lockbit", "blackcat", "alphv", "cl0p", "clop", "revil", "conti",
    "hive", "darkside", "ryuk", "maze", "akira", "play", "royal",
    "emotet", "qakbot", "qbot", "trickbot", "bazarloader", "icedid",
    "cobalt strike", "metasploit", "mimikatz", "lazagne",
    "redline stealer", "vidar", "raccoon", "agent tesla", "formbook",
    "asyncrat", "nanocore", "njrat", "remcos", "xworm",
    "wannacry", "notpetya", "industroyer", "triton", "stuxnet",
]

PRIVATE_IP_RANGES = [
    re.compile(r"^10\."),
    re.compile(r"^172\.(1[6-9]|2\d|3[01])\."),
    re.compile(r"^192\.168\."),
    re.compile(r"^127\."),
    re.compile(r"^0\.0\.0\.0$"),
]


def is_private_ip(ip: str) -> bool:
    return any(pattern.match(ip) for pattern in PRIVATE_IP_RANGES)


def extract_cves(raw_text: str) -> list[str]:
    return list({m.upper() for m in CVE_PATTERN.findall(raw_text)})


def extract_ips(raw_text: str) -> list[str]:
    all_ips = IPV4_PATTERN.findall(raw_text)
    return list({ip for ip in all_ips if not is_private_ip(ip)})


def extract_domains(raw_text: str, extracted_urls: list[str]) -> list[str]:
    url_domains: set[str] = set()
    for url in extracted_urls:
        match = re.search(r"https?://([^/\s?#]+)", url, re.IGNORECASE)
        if match:
            url_domains.add(match.group(1).lower())

    raw_domains = {d.lower() for d in DOMAIN_PATTERN.findall(raw_text)}
    return list(raw_domains - url_domains)


def extract_hashes(raw_text: str) -> tuple[list[str], list[str], list[str]]:
    sha256 = list({m for m in SHA256_PATTERN.findall(raw_text)})
    remaining = SHA256_PATTERN.sub(" ", raw_text)
    sha1 = list({m for m in SHA1_PATTERN.findall(remaining)})
    remaining = SHA1_PATTERN.sub(" ", remaining)
    md5 = list({m for m in MD5_PATTERN.findall(remaining)})
    return md5, sha1, sha256


def extract_emails(raw_text: str) -> list[str]:
    return list({m.lower() for m in EMAIL_PATTERN.findall(raw_text)})


def extract_urls(raw_text: str) -> list[str]:
    return list({m for m in URL_PATTERN.findall(raw_text)})


def extract_registry_keys(raw_text: str) -> list[str]:
    return list({m for m in REGISTRY_KEY_PATTERN.findall(raw_text)})


def extract_file_paths(raw_text: str) -> list[str]:
    return list({m for m in FILE_PATH_PATTERN.findall(raw_text)})


def extract_threat_actors(raw_text: str) -> list[str]:
    lower_text = raw_text.lower()
    return [actor for actor in KNOWN_THREAT_ACTORS if actor in lower_text]


def extract_malware_families(raw_text: str) -> list[str]:
    lower_text = raw_text.lower()
    return [family for family in KNOWN_MALWARE_FAMILIES if family in lower_text]


def extract_iocs(raw_text: str, prefetched_ioc_markers: dict = None) -> IOCBundle:
    bundle = IOCBundle()

    if prefetched_ioc_markers:
        bundle.cves = [c.upper() for c in prefetched_ioc_markers.get("cves", [])]
        bundle.ips = [ip for ip in prefetched_ioc_markers.get("ips", []) if not is_private_ip(ip)]
        bundle.hashes_md5 = prefetched_ioc_markers.get("hashes", [])
    else:
        bundle.cves = extract_cves(raw_text)
        bundle.ips = extract_ips(raw_text)
        md5, sha1, sha256 = extract_hashes(raw_text)
        bundle.hashes_md5 = md5
        bundle.hashes_sha1 = sha1
        bundle.hashes_sha256 = sha256

    bundle.urls = extract_urls(raw_text)
    bundle.domains = extract_domains(raw_text, bundle.urls)
    bundle.emails = extract_emails(raw_text)
    bundle.registry_keys = extract_registry_keys(raw_text)
    bundle.file_paths = extract_file_paths(raw_text)
    bundle.threat_actor_names = extract_threat_actors(raw_text)
    bundle.malware_family_names = extract_malware_families(raw_text)

    return bundle


def ioc_bundle_to_dict(bundle: IOCBundle) -> dict:
    return {
        "cves": bundle.cves,
        "ips": bundle.ips,
        "domains": bundle.domains,
        "hashes_md5": bundle.hashes_md5,
        "hashes_sha1": bundle.hashes_sha1,
        "hashes_sha256": bundle.hashes_sha256,
        "emails": bundle.emails,
        "urls": bundle.urls,
        "registry_keys": bundle.registry_keys,
        "file_paths": bundle.file_paths,
        "threat_actor_names": bundle.threat_actor_names,
        "malware_family_names": bundle.malware_family_names,
    }
