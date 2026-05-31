import uuid
import time
import requests
from datetime import datetime, timezone
from app.api.kafka_consumers.app_kafka.kafka_producer import publish_event
from app.api.kafka_consumers.config.settings import settings
from app.api.kafka_consumers.app_logging.logger import get_logger

logger = get_logger(__name__)

KAFKA_TOPIC = "raw-abuseipdb-events"

ABUSEIPDB_API_URL = "https://api.abuseipdb.com/api/v2/blacklist"


def build_raw_abuseipdb_event(entry: dict) -> dict:
    return {
        "event_id": str(uuid.uuid4()),
        "vendor": extract_vendor_from_isp(entry.get("isp", "")),
        "event_type": "abuseipdb",
        "severity": "unknown",
        "risk_score": 0,
        "confidence_score": 0,
        "source": "https://www.abuseipdb.com",
        "timestamp": entry.get("lastReportedAt") or datetime.now(timezone.utc).isoformat(),
        "_raw": {
            "ip_address": entry.get("ipAddress", ""),
            "abuse_confidence_score": entry.get("abuseConfidenceScore", 0),
            "country_code": entry.get("countryCode", ""),
            "isp": entry.get("isp", ""),
            "domain": entry.get("domain", ""),
            "total_reports": entry.get("totalReports", 0),
            "num_distinct_users": entry.get("numDistinctUsers", 0),
            "last_reported_at": entry.get("lastReportedAt", ""),
        }
    }


def extract_vendor_from_isp(isp: str) -> str:
    if not isp:
        return "unknown"
    return isp.lower().replace(" ", "_").replace(",", "")[:64]


def fetch_abuseipdb_events() -> list[dict]:
    headers = {
        "Key": settings.ABUSEIPDB_API_KEY,
        "Accept": "application/json",
    }
    params = {
        "confidenceMinimum": 90,
        "limit": 50,
    }
    response = requests.get(
        ABUSEIPDB_API_URL,
        headers=headers,
        params=params,
        timeout=20,
    )
    response.raise_for_status()
    data = response.json()
    return data.get("data", [])

def execute_abuseipdb_ingestion_cycle() -> None:

    logger.info("abuseipdb ingestion cycle started")

    try:

        entries = fetch_abuseipdb_events()

        published_count = 0

        for entry in entries:

            event = build_raw_abuseipdb_event(entry)

            publish_event(KAFKA_TOPIC, event)

            published_count += 1

        logger.info(
            f"published {published_count} "
            f"abuseipdb events to {KAFKA_TOPIC}"
        )

    except requests.HTTPError as exc:

        logger.error(f"abuseipdb api http error: {exc}")

    except Exception as exc:

        logger.error(
            f"abuseipdb ingestion cycle error: {exc}"
        )


def run_abuseipdb_producer() -> None:

    logger.info("abuseipdb_producer started")

    while True:

        execute_abuseipdb_ingestion_cycle()

        time.sleep(
            settings.SCHEDULER_ABUSEIPDB_INTERVAL_SECONDS
        )