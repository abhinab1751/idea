import re
import html
import unicodedata


BOILERPLATE_PATTERNS: list[str] = [
    r"subscribe to our newsletter.*",
    r"click here to read more.*",
    r"read the full article.*",
    r"all rights reserved.*",
    r"terms of service.*",
    r"privacy policy.*",
    r"cookie policy.*",
    r"follow us on.*",
    r"share this article.*",
    r"advertisement.*",
    r"sponsored content.*",
    r"©\s*\d{4}.*",
    r"published by.*",
    r"written by.*",
    r"posted by.*",
    r"updated:.*",
    r"originally published.*",
]

NOISE_CHARS_PATTERN = re.compile(r"[^\w\s\-.,:()/'\"]")
WHITESPACE_PATTERN = re.compile(r"\s+")
URL_PATTERN = re.compile(r"http\S+|www\.\S+|ftp\.\S+")
HTML_TAG_PATTERN = re.compile(r"<[^>]+>")
EMAIL_PATTERN = re.compile(r"\b[\w.+-]+@[\w-]+\.[a-z]{2,}\b")
IP_ADDRESS_PATTERN = re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")
HASH_PATTERN = re.compile(r"\b[a-f0-9]{32,64}\b")
CVE_PRESERVE_PATTERN = re.compile(r"cve-\d{4}-\d{4,7}", re.IGNORECASE)


def strip_html_tags(text: str) -> str:
    text = html.unescape(text)
    return HTML_TAG_PATTERN.sub(" ", text)


def normalize_unicode(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")


def remove_urls(text: str) -> str:
    return URL_PATTERN.sub(" ", text)


def remove_emails(text: str) -> str:
    return EMAIL_PATTERN.sub(" ", text)


def preserve_and_extract_ioc_markers(text: str) -> tuple[str, dict]:
    ips = IP_ADDRESS_PATTERN.findall(text)
    hashes = HASH_PATTERN.findall(text)
    cves = CVE_PRESERVE_PATTERN.findall(text)

    text = IP_ADDRESS_PATTERN.sub(" __IP__ ", text)
    text = HASH_PATTERN.sub(" __HASH__ ", text)

    return text, {
        "ips": list(set(ips)),
        "hashes": list(set(hashes)),
        "cves": [c.upper() for c in cves],
    }


def remove_boilerplate(text: str) -> str:
    for pattern in BOILERPLATE_PATTERNS:
        text = re.sub(pattern, " ", text, flags=re.IGNORECASE)
    return text


def remove_noise_characters(text: str) -> str:
    return NOISE_CHARS_PATTERN.sub(" ", text)


def collapse_whitespace(text: str) -> str:
    return WHITESPACE_PATTERN.sub(" ", text).strip()


def clean_raw_text(raw_text: str) -> tuple[str, dict]:
    if not raw_text or not raw_text.strip():
        return "", {"ips": [], "hashes": [], "cves": []}

    text = strip_html_tags(raw_text)
    text = normalize_unicode(text)
    text = remove_urls(text)
    text = remove_emails(text)
    text = remove_boilerplate(text)
    text, ioc_markers = preserve_and_extract_ioc_markers(text)
    text = remove_noise_characters(text)
    text = collapse_whitespace(text)
    text = text.lower()

    return text, ioc_markers


def truncate_text(text: str, max_chars: int = 2000) -> str:
    if len(text) <= max_chars:
        return text
    cutoff = text.rfind(" ", 0, max_chars)
    return text[:cutoff] if cutoff != -1 else text[:max_chars]
