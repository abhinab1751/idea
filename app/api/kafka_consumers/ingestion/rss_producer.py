import uuid
import time
import feedparser
import requests
from datetime import datetime, timezone
from app.api.kafka_consumers.app_kafka.kafka_producer import publish_event
from app.api.kafka_consumers.config.settings import settings
from app.api.kafka_consumers.app_logging.logger import get_logger

logger = get_logger(__name__)

KAFKA_TOPIC = "raw-news-events"

RSS_FEEDS = [
    "https://feeds.feedburner.com/TheHackersNews",
    "https://www.bleepingcomputer.com/feed/",
    "https://krebsonsecurity.com/feed/",
    "https://www.darkreading.com/rss.xml",
    "https://threatpost.com/feed/",
    "https://www.securityweek.com/feed",
]


def build_raw_rss_event(entry: dict, feed_url: str) -> dict:
    published = extract_published_timestamp(entry)
    return {
        "event_id": str(uuid.uuid4()),
        "vendor": extract_vendor_from_feed_url(feed_url),
        "event_type": "rss",
        "severity": "unknown",
        "risk_score": 0,
        "confidence_score": 0,
        "source": entry.get("link", feed_url),
        "timestamp": published,
        "_raw": {
            "title": entry.get("title", ""),
            "summary": entry.get("summary", ""),
            "feed_url": feed_url,
            "tags": extract_tags(entry),
        }
    }


def extract_published_timestamp(entry: dict) -> str:
    if entry.get("published_parsed"):
        try:
            dt = datetime(*entry["published_parsed"][:6], tzinfo=timezone.utc)
            return dt.isoformat()
        except Exception:
            pass
    return datetime.now(timezone.utc).isoformat()


def extract_vendor_from_feed_url(feed_url: str) -> str:
    try:
        from urllib.parse import urlparse
        hostname = urlparse(feed_url).hostname or ""
        parts = hostname.replace("www.", "").split(".")
        return parts[0].lower() if parts else "unknown"
    except Exception:
        return "unknown"


def extract_tags(entry: dict) -> list[str]:
    tags = entry.get("tags", [])
    return [t.get("term", "") for t in tags if t.get("term")]


def fetch_rss_feed(feed_url: str) -> list[dict]:
    parsed = feedparser.parse(feed_url)
    return parsed.get("entries", [])

def execute_rss_ingestion_cycle() -> None:

    logger.info("rss ingestion cycle started")

    try:
        feeds = fetch_rss_events()

        published_count = 0

        for item in feeds:
            event = build_raw_rss_event(item)
            publish_event(KAFKA_TOPIC, event)
            published_count += 1

        logger.info(
            f"published {published_count} rss events to {KAFKA_TOPIC}"
        )

    except requests.HTTPError as exc:
        logger.error(f"rss http error: {exc}")

    except Exception as exc:
        logger.error(f"rss ingestion cycle error: {exc}")

def run_rss_producer() -> None:

    logger.info("rss_producer started")

    while True:

        execute_rss_ingestion_cycle()

        time.sleep(
            settings.SCHEDULER_RSS_INTERVAL_SECONDS
        )