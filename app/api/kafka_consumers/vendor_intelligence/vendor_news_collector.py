import uuid
import time
import requests
from datetime import datetime, timezone
from app.api.kafka_consumers.vendor_intelligence.vendor_registry import (
    get_all_vendor_ids,
    lookup_vendor,
)
from app.api.kafka_consumers.app_kafka.kafka_producer import publish_event
from app.api.kafka_consumers.config.settings import settings
from app.api.kafka_consumers.app_logging.logger import get_logger

logger = get_logger(__name__)

KAFKA_TOPIC = "raw-news-events"

NEWSAPI_URL = "https://newsapi.org/v2/everything"


def build_vendor_news_query(vendor_id: str) -> str:
    profile = lookup_vendor(vendor_id)
    if not profile:
        return vendor_id
    terms = [profile.vendor_name] + profile.aliases[:2]
    return " OR ".join(f'"{t}"' for t in terms)


def fetch_vendor_news(vendor_id: str) -> list[dict]:
    query = build_vendor_news_query(vendor_id)
    params = {
        "q": f"{query} AND (breach OR vulnerability OR attack OR hack OR ransomware)",
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": 10,
        "apiKey": settings.NEWS_API_KEY,
    }
    response = requests.get(
        NEWSAPI_URL,
        params=params,
        timeout=15,
    )
    response.raise_for_status()
    data = response.json()
    return data.get("articles", [])


def build_raw_vendor_news_event(article: dict, vendor_id: str) -> dict:
    profile = lookup_vendor(vendor_id)
    return {
        "event_id": str(uuid.uuid4()),
        "vendor": vendor_id,
        "event_type": "vendor_news",
        "severity": "unknown",
        "risk_score": 0,
        "confidence_score": 0,
        "source": article.get("url", ""),
        "timestamp": article.get("publishedAt") or datetime.now(timezone.utc).isoformat(),
        "_raw": {
            "title": article.get("title", ""),
            "description": article.get("description", ""),
            "content": article.get("content", ""),
            "source_name": article.get("source", {}).get("name", ""),
            "vendor_id": vendor_id,
            "vendor_name": profile.vendor_name if profile else vendor_id,
            "industry": profile.industry if profile else None,
            "criticality": profile.criticality if profile else "unknown",
        }
    }


def run_vendor_news_collector() -> None:
    logger.info("vendor_news_collector started")
    vendor_ids = get_all_vendor_ids()
    while True:
        for vendor_id in vendor_ids:
            try:
                articles = fetch_vendor_news(vendor_id)
                for article in articles:
                    event = build_raw_vendor_news_event(article, vendor_id)
                    publish_event(KAFKA_TOPIC, event)
                logger.info(
                    f"published {len(articles)} vendor news events for {vendor_id} to {KAFKA_TOPIC}"
                )
            except requests.HTTPError as exc:
                logger.error(f"newsapi http error for vendor {vendor_id}: {exc}")
            except Exception as exc:
                logger.error(f"vendor_news_collector error for vendor {vendor_id}: {exc}")
            time.sleep(settings.VENDOR_NEWS_INTER_VENDOR_DELAY_SECONDS)
        time.sleep(settings.VENDOR_NEWS_POLL_INTERVAL_SECONDS)