import uuid
import time
import requests
from datetime import datetime, timezone
from app.api.kafka_consumers.app_kafka.kafka_producer import publish_event
from app.api.kafka_consumers.config.settings import settings
from app.api.kafka_consumers.app_logging.logger import get_logger

logger = get_logger(__name__)

KAFKA_TOPIC = "raw-cisa-events"

CISA_KEV_URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"


SEEN_CISA_CVE_IDS: set[str] = set()


def build_raw_cisa_event(vuln: dict) -> dict:
    return {
        "event_id": str(uuid.uuid4()),
        "vendor": extract_vendor_from_vuln(vuln),
        "event_type": "cisa_kev",
        "severity": "unknown",
        "risk_score": 0,
        "confidence_score": 0,
        "source": CISA_KEV_URL,
        "timestamp": vuln.get("dateAdded") or datetime.now(timezone.utc).isoformat(),
        "_raw": {
            "cve_id": vuln.get("cveID", ""),
            "vendor_project": vuln.get("vendorProject", ""),
            "product": vuln.get("product", ""),
            "vulnerability_name": vuln.get("vulnerabilityName", ""),
            "short_description": vuln.get("shortDescription", ""),
            "required_action": vuln.get("requiredAction", ""),
            "due_date": vuln.get("dueDate", ""),
            "known_ransomware_use": vuln.get("knownRansomwareCampaignUse", "Unknown"),
        }
    }


def extract_vendor_from_vuln(vuln: dict) -> str:
    vendor_project = vuln.get("vendorProject", "")
    if vendor_project:
        return vendor_project.lower().replace(" ", "_")
    return "unknown"


def fetch_cisa_events() -> list[dict]:
    response = requests.get(
        CISA_KEV_URL,
        timeout=20,
    )
    response.raise_for_status()
    data = response.json()
    return data.get("vulnerabilities", [])

def execute_cisa_ingestion_cycle() -> None:

    logger.info("cisa ingestion cycle started")

    try:

        vulnerabilities = fetch_cisa_events()

        new_events = [
            vuln
            for vuln in vulnerabilities
            if vuln.get("cveID") not in SEEN_CISA_CVE_IDS
        ]

        published_count = 0

        for vuln in new_events:

            event = build_raw_cisa_event(vuln)

            publish_event(KAFKA_TOPIC, event)

            SEEN_CISA_CVE_IDS.add(
                vuln.get("cveID", "")
            )

            published_count += 1

        logger.info(
            f"published {published_count} "
            f"cisa events to {KAFKA_TOPIC}"
        )

    except requests.HTTPError as exc:

        logger.error(f"cisa api http error: {exc}")

    except Exception as exc:

        logger.error(f"cisa ingestion cycle error: {exc}")


def run_cisa_producer() -> None:

    logger.info("cisa_producer started")

    while True:

        execute_cisa_ingestion_cycle()

        time.sleep(
            settings.SCHEDULER_CISA_INTERVAL_SECONDS
        )