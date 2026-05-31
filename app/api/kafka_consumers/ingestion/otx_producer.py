import uuid
import time
import requests
from datetime import datetime, timezone
from app.api.kafka_consumers.app_kafka.kafka_producer import publish_event
from app.api.kafka_consumers.config.settings import settings
from app.api.kafka_consumers.app_logging.logger import get_logger

logger = get_logger(__name__)

KAFKA_TOPIC = "raw-otx-events"

OTX_API_URL = "https://otx.alienvault.com/api/v1/pulses/subscribed"


def build_raw_otx_event(pulse: dict) -> dict:
    return {
        "event_id": str(uuid.uuid4()),
        "vendor": extract_vendor_from_pulse(pulse),
        "event_type": "otx_pulse",
        "severity": "unknown",
        "risk_score": 0,
        "confidence_score": 0,
        "source": f"https://otx.alienvault.com/pulse/{pulse.get('id', '')}",
        "timestamp": pulse.get("created") or datetime.now(timezone.utc).isoformat(),
        "_raw": {
            "pulse_id": pulse.get("id", ""),
            "name": pulse.get("name", ""),
            "description": pulse.get("description", ""),
            "tlp": pulse.get("tlp", ""),
            "tags": pulse.get("tags", []),
            "malware_families": pulse.get("malware_families", []),
            "attack_ids": extract_attack_ids(pulse),
            "indicator_count": pulse.get("indicator_count", 0),
            "targeted_countries": pulse.get("targeted_countries", []),
            "industries": pulse.get("industries", []),
        }
    }


def extract_vendor_from_pulse(pulse: dict) -> str:
    industries = pulse.get("industries", [])
    if industries:
        return industries[0].lower().replace(" ", "_")
    targeted = pulse.get("targeted_countries", [])
    if targeted:
        return targeted[0].lower()
    return "unknown"


def extract_attack_ids(pulse: dict) -> list[str]:
    attack_ids = pulse.get("attack_ids", [])
    return [a.get("id", "") for a in attack_ids if a.get("id")]


def fetch_otx_events(page: int = 1) -> list[dict]:
    headers = {
        "X-OTX-API-KEY": settings.OTX_API_KEY,
    }
    params = {
        "limit": 20,
        "page": page,
    }
    response = requests.get(
        OTX_API_URL,
        headers=headers,
        params=params,
        timeout=20,
    )
    response.raise_for_status()
    data = response.json()
    return data.get("results", [])

def execute_otx_ingestion_cycle() -> None:

    logger.info("otx ingestion cycle started")

    try:

        pulses = fetch_otx_events(page=1)

        published_count = 0

        for pulse in pulses:

            event = build_raw_otx_event(pulse)

            publish_event(KAFKA_TOPIC, event)

            published_count += 1

        logger.info(
            f"published {published_count} "
            f"otx pulse events to {KAFKA_TOPIC}"
        )

    except requests.HTTPError as exc:

        logger.error(f"otx api http error: {exc}")

    except Exception as exc:

        logger.error(f"otx ingestion cycle error: {exc}")


def run_otx_producer() -> None:

    logger.info("otx_producer started")

    while True:

        execute_otx_ingestion_cycle()

        time.sleep(
            settings.SCHEDULER_OTX_INTERVAL_SECONDS
        )