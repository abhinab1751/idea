import uuid
import time
import requests
from datetime import datetime, timezone
from app.api.kafka_consumers.app_kafka.kafka_producer import publish_event
from app.api.kafka_consumers.config.settings import settings
from app.api.kafka_consumers.app_logging.logger import get_logger

logger = get_logger(__name__)

KAFKA_TOPIC = "raw-cve-events"

NVD_API_URL = "https://services.nvd.nist.gov/rest/json/cves/2.0"


def build_raw_cve_event(cve_item: dict) -> dict:
    cve = cve_item.get("cve", {})
    cve_id = cve.get("id", "")
    descriptions = cve.get("descriptions", [])
    description_text = next(
        (d["value"] for d in descriptions if d.get("lang") == "en"), ""
    )
    metrics = cve.get("metrics", {})
    cvss_score = extract_cvss_score(metrics)
    published = cve.get("published") or datetime.now(timezone.utc).isoformat()

    return {
        "event_id": str(uuid.uuid4()),
        "vendor": extract_vendor_from_cve(cve),
        "event_type": "cve",
        "severity": "unknown",
        "risk_score": 0,
        "confidence_score": 0,
        "source": f"https://nvd.nist.gov/vuln/detail/{cve_id}",
        "timestamp": published,
        "_raw": {
            "cve_id": cve_id,
            "description": description_text,
            "cvss_score": cvss_score,
            "weaknesses": extract_weaknesses(cve),
        }
    }


def extract_cvss_score(metrics: dict) -> float:
    for version_key in ("cvssMetricV31", "cvssMetricV30", "cvssMetricV2"):
        entries = metrics.get(version_key, [])
        if entries:
            return entries[0].get("cvssData", {}).get("baseScore", 0.0)
    return 0.0


def extract_weaknesses(cve: dict) -> list[str]:
    result = []
    for weakness in cve.get("weaknesses", []):
        for desc in weakness.get("description", []):
            if desc.get("lang") == "en":
                result.append(desc.get("value", ""))
    return result


def extract_vendor_from_cve(cve: dict) -> str:
    configurations = cve.get("configurations", [])
    for config in configurations:
        for node in config.get("nodes", []):
            for match in node.get("cpeMatch", []):
                criteria = match.get("criteria", "")
                parts = criteria.split(":")
                if len(parts) >= 4:
                    return parts[3].lower()
    return "unknown"


def fetch_cve_events() -> list[dict]:
    params = {
        "resultsPerPage": 20,
        "startIndex": 0,
    }
    headers = {}
    if settings.NVD_API_KEY:
        headers["apiKey"] = settings.NVD_API_KEY

    response = requests.get(
        NVD_API_URL,
        params=params,
        headers=headers,
        timeout=20,
    )
    response.raise_for_status()
    data = response.json()
    return data.get("vulnerabilities", [])



def execute_cve_ingestion_cycle() -> None:

    logger.info("cve ingestion cycle started")

    try:

        vulnerabilities = fetch_cve_events()

        published_count = 0

        for item in vulnerabilities:

            event = build_raw_cve_event(item)

            publish_event(KAFKA_TOPIC, event)

            published_count += 1

        logger.info(
            f"published {published_count} "
            f"cve events to {KAFKA_TOPIC}"
        )

    except requests.HTTPError as exc:

        logger.error(f"nvd api http error: {exc}")

    except Exception as exc:

        logger.error(f"cve ingestion cycle error: {exc}")


def run_cve_producer() -> None:

    logger.info("cve_producer started")

    while True:

        execute_cve_ingestion_cycle()

        time.sleep(
            settings.SCHEDULER_CVE_INTERVAL_SECONDS
        )