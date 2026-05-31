import time
import requests
import time
import json
from kafka import KafkaProducer
from kafka.errors import KafkaError

from app.api.kafka_consumers.config.settings import settings
from app.api.kafka_consumers.config.constants import (
    HEALTH_STATUS_HEALTHY,
    HEALTH_STATUS_DEGRADED,
    HEALTH_STATUS_UNHEALTHY,
    NEWS_API_CONFIG,
    KAFKA_TOPIC_RAW_NEWS,
)
from app.api.kafka_consumers.app_logging.logger import getLogger

logger = getLogger("garuda.monitoring.health_check")


def runKafkaHealthCheck() -> dict:
    status = HEALTH_STATUS_UNHEALTHY
    detail = ""
    try:
        producer = KafkaProducer(
            bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
            request_timeout_ms=5000,
        )
        producer.close()
        status = HEALTH_STATUS_HEALTHY
        detail = "Kafka broker reachable"
    except KafkaError as e:
        status = HEALTH_STATUS_UNHEALTHY
        detail = f"Kafka unreachable: {str(e)}"
        logger.error(f"Kafka health check failed: {str(e)}")
    except Exception as e:
        status = HEALTH_STATUS_UNHEALTHY
        detail = f"Kafka check error: {str(e)}"
        logger.error(f"Kafka health check exception: {str(e)}")

    return {"service": "kafka", "status": status, "detail": detail}


def runNewsApiHealthCheck() -> dict:
    import requests
    status = HEALTH_STATUS_UNHEALTHY
    detail = ""
    try:
        url = f"{settings.NEWS_API_BASE_URL}/top-headlines"
        params = {"apiKey": settings.NEWS_API_KEY, "pageSize": 1, "language": "en"}
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            status = HEALTH_STATUS_HEALTHY
            detail = "NewsAPI reachable"
        else:
            status = HEALTH_STATUS_DEGRADED
            detail = f"NewsAPI returned status {response.status_code}"
            logger.warning(f"NewsAPI health check degraded: {response.status_code}")
    except Exception as e:
        status = HEALTH_STATUS_UNHEALTHY
        detail = f"NewsAPI unreachable: {str(e)}"
        logger.error(f"NewsAPI health check failed: {str(e)}")

    return {"service": "news_api", "status": status, "detail": detail}


def runCisaHealthCheck() -> dict:
    import requests
    status = HEALTH_STATUS_UNHEALTHY
    detail = ""
    try:
        response = requests.get(settings.CISA_KEV_URL, timeout=10)
        if response.status_code == 200:
            status = HEALTH_STATUS_HEALTHY
            detail = "CISA KEV feed reachable"
        else:
            status = HEALTH_STATUS_DEGRADED
            detail = f"CISA returned status {response.status_code}"
            logger.warning(f"CISA health check degraded: {response.status_code}")
    except Exception as e:
        status = HEALTH_STATUS_UNHEALTHY
        detail = f"CISA unreachable: {str(e)}"
        logger.error(f"CISA health check failed: {str(e)}")

    return {"service": "cisa_kev", "status": status, "detail": detail}


def runOtxHealthCheck() -> dict:
    import requests
    status = HEALTH_STATUS_UNHEALTHY
    detail = ""
    try:
        url = f"{settings.OTX_BASE_URL}/pulses/subscribed"
        headers = {"X-OTX-API-KEY": settings.OTX_API_KEY}
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            status = HEALTH_STATUS_HEALTHY
            detail = "OTX API reachable"
        else:
            status = HEALTH_STATUS_DEGRADED
            detail = f"OTX returned status {response.status_code}"
            logger.warning(f"OTX health check degraded: {response.status_code}")
    except Exception as e:
        status = HEALTH_STATUS_UNHEALTHY
        detail = f"OTX unreachable: {str(e)}"
        logger.error(f"OTX health check failed: {str(e)}")

    return {"service": "otx", "status": status, "detail": detail}


def runHealthCheck() -> dict:
    logger.info("Running full system health check")

    start_time = time.time()

    checks = [
        runKafkaHealthCheck(),
        runNewsApiHealthCheck(),
        runCisaHealthCheck(),
        runOtxHealthCheck(),
    ]

    statuses = [check["status"] for check in checks]

    if all(s == HEALTH_STATUS_HEALTHY for s in statuses):
        overall = HEALTH_STATUS_HEALTHY
    elif HEALTH_STATUS_UNHEALTHY in statuses:
        overall = HEALTH_STATUS_DEGRADED
    else:
        overall = HEALTH_STATUS_DEGRADED

    elapsed = round(time.time() - start_time, 3)

    result = {
        "overall_status": overall,
        "checks": checks,
        "duration_seconds": elapsed,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }

    logger.info(f"Health check completed: overall={overall} duration={elapsed}s")

    return result