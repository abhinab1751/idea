import uuid
import time
import requests

from datetime import datetime, timezone

from app.api.kafka_consumers.app_kafka.kafka_producer import publish_event
from app.api.kafka_consumers.config.settings import settings
from app.api.kafka_consumers.app_logging.logger import get_logger


logger = get_logger(__name__)

KAFKA_TOPIC = "raw-news-events"

CYBER_KEYWORDS = [
    "ransomware",
    "data breach",
    "cyberattack",
    "vulnerability",
    "malware",
    "phishing",
    "zero-day",
    "exploit",
    "supply chain attack",
    "threat actor",
    "CVE",
    "incident response",
    "DDoS",
    "APT",
]

CYBER_FILTER_KEYWORDS = [
    "ransomware",
    "cyberattack",
    "data breach",
    "vulnerability",
    "malware",
    "phishing",
    "zero-day",
    "exploit",
    "apt",
    "breach",
    "hacked",
    "security",
    "threat",
    "cve",
    "ddos",
    "ai",
    "hack",
    "attacker",
    "breached",
    "infosec",
    "cybersecurity",
]

NON_CYBER_REJECT_KEYWORDS = [
    "sports",
    "football",
    "basketball",
    "movie",
    "music",
    "celebrity",
    "politics",
    "election",
    "stock",
    "market",
    "entertainment",
]

def is_cyber_article(article: dict) -> bool:

    title = (article.get("title") or "").lower()
    description = (article.get("description") or "").lower()
    content = (article.get("content") or "").lower()

    source_name = (
        (article.get("source") or {}).get("name") or ""
    ).lower()

    combined_text = " ".join([
        title,
        description,
        content,
        source_name,
    ])

    for keyword in NON_CYBER_REJECT_KEYWORDS:
        if keyword in combined_text:
            return False

    for keyword in CYBER_FILTER_KEYWORDS:
        if keyword in combined_text:
            return True

    return False

def extract_vendor_hint(source_name: str) -> str:

    if not source_name:
        return "unknown"

    return source_name.lower().replace(" ", "_")

def build_raw_news_event(article: dict) -> dict:

    return {
        "event_id": str(uuid.uuid4()),
        "vendor": extract_vendor_hint(
            article.get("source", {}).get("name", "")
        ),
        "event_type": "news",
        "severity": "unknown",
        "risk_score": 0,
        "confidence_score": 0,
        "source": article.get("url", ""),
        "timestamp": (
            article.get("publishedAt")
            or datetime.now(timezone.utc).isoformat()
        ),
        "_raw": {
            "title": article.get("title", ""),
            "description": article.get("description", ""),
            "content": article.get("content", ""),
            "source_name": (
                article.get("source", {}).get("name", "")
            ),
        },
    }

def fetch_news_events() -> list[dict]:

    query = (
    '("cyber attack" OR ransomware OR phishing OR malware '
    'OR vulnerability OR CVE OR "data breach")'
    )   

    params = {
        "q": query,
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": 20,
        "apiKey": settings.NEWS_API_KEY,
    }

    response = requests.get(
        "https://newsapi.org/v2/everything",
        params=params,
        timeout=15,
    )

    response.raise_for_status()

    data = response.json()

    return data.get("articles", [])




def execute_news_ingestion_cycle() -> None:

    logger.info("news ingestion cycle started")

    try:
        articles = fetch_news_events()

        published_count = 0

        for article in articles:

            if not is_cyber_article(article):
                continue

            event = build_raw_news_event(article)

            publish_event(KAFKA_TOPIC, event)

            published_count += 1

        logger.info(
            f"published {published_count} "
            f"cyber news events to {KAFKA_TOPIC}"
        )

    except requests.HTTPError as exc:

        logger.error(f"news api http error: {exc}")

    except Exception as exc:

        logger.error(f"news ingestion cycle error: {exc}")


def run_news_api_producer() -> None:

    logger.info("news_api_producer started")

    while True:

        execute_news_ingestion_cycle()

        time.sleep(
            settings.SCHEDULER_NEWS_INTERVAL_SECONDS
        )
if __name__ == "__main__":

    run_news_api_producer()