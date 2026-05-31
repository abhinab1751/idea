import uuid
import time
import requests
from datetime import datetime, timezone
from app.api.kafka_consumers.app_kafka.kafka_producer import publish_event
from app.api.kafka_consumers.config.settings import settings
from app.api.kafka_consumers.app_logging.logger import get_logger

logger = get_logger(__name__)

KAFKA_TOPIC = "raw-phishing-events"

OPENPHISH_FEED_URL = "https://openphish.com/feed.txt"


def build_raw_phishing_event(url: str) -> dict:
    return {
        "event_id": str(uuid.uuid4()),
        "vendor": extract_vendor_from_url(url),
        "event_type": "phishing",
        "severity": "unknown",
        "risk_score": 0,
        "confidence_score": 0,
        "source": OPENPHISH_FEED_URL,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "_raw": {
            "phishing_url": url,
            "domain": extract_domain_from_url(url),
        }
    }


def extract_domain_from_url(url: str) -> str:
    try:
        from urllib.parse import urlparse
        parsed = urlparse(url)
        return parsed.hostname or "unknown"
    except Exception:
        return "unknown"


def extract_vendor_from_url(url: str) -> str:
    try:
        from urllib.parse import urlparse
        hostname = urlparse(url).hostname or ""
        parts = hostname.replace("www.", "").split(".")
        return parts[0].lower() if parts else "unknown"
    except Exception:
        return "unknown"


def fetch_phishing_urls() -> list[str]:
    response = requests.get(
        OPENPHISH_FEED_URL,
        timeout=20,
        headers={"User-Agent": "GARUDA-Stream-Engine/1.0"},
    )
    response.raise_for_status()
    lines = response.text.strip().splitlines()
    return [line.strip() for line in lines if line.strip().startswith("http")]


def execute_phishing_ingestion_cycle() -> None:

    logger.info("phishing ingestion cycle started")

    try:

        urls = fetch_phishing_urls()

        published_count = 0

        for url in urls:

            event = build_raw_phishing_event(url)

            publish_event(KAFKA_TOPIC, event)

            published_count += 1

        logger.info(
            f"published {published_count} "
            f"phishing events to {KAFKA_TOPIC}"
        )

    except requests.HTTPError as exc:

        logger.error(f"openphish api http error: {exc}")

    except Exception as exc:

        logger.error(
            f"phishing ingestion cycle error: {exc}"
        )


def run_phishing_feed_producer() -> None:

    logger.info("phishing_feed_producer started")

    while True:

        execute_phishing_ingestion_cycle()

        time.sleep(
            settings.SCHEDULER_PHISHING_INTERVAL_SECONDS
        )