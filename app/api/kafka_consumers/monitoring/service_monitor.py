import time
import threading

from app.api.kafka_consumers.monitoring.health_check import runHealthCheck
from app.api.kafka_consumers.monitoring.metrics import getMetricsSummary, setGauge
from app.api.kafka_consumers.config.settings import settings
from app.api.kafka_consumers.config.constants import (
    HEALTH_STATUS_HEALTHY,
    HEALTH_STATUS_DEGRADED,
    HEALTH_STATUS_UNHEALTHY,
)
from app.api.kafka_consumers.app_logging.logger import getLogger

logger = getLogger("garuda.monitoring.service_monitor")

_monitor_thread = None
_stop_event = threading.Event()
_last_health_report = {}
_monitor_running = False


def _runMonitorLoop():
    global _last_health_report

    logger.info("Service monitor loop started")

    while not _stop_event.is_set():
        try:
            health_report = runHealthCheck()
            _last_health_report = health_report

            overall = health_report.get("overall_status", HEALTH_STATUS_UNHEALTHY)

            if overall == HEALTH_STATUS_HEALTHY:
                setGauge("system_health_status", 1.0)
            elif overall == HEALTH_STATUS_DEGRADED:
                setGauge("system_health_status", 0.5)
            else:
                setGauge("system_health_status", 0.0)

            checks = health_report.get("checks", [])
            for check in checks:
                service = check.get("service", "unknown")
                status = check.get("status", HEALTH_STATUS_UNHEALTHY)
                if status == HEALTH_STATUS_HEALTHY:
                    setGauge(f"service_health_{service}", 1.0)
                elif status == HEALTH_STATUS_DEGRADED:
                    setGauge(f"service_health_{service}", 0.5)
                else:
                    setGauge(f"service_health_{service}", 0.0)

            metrics_summary = getMetricsSummary()

            logger.info(
                f"Service monitor report | "
                f"overall={overall} | "
                f"total_ingested={metrics_summary['counters'].get('total_ingested_events', 0)} | "
                f"total_errors={metrics_summary['counters'].get('total_ingestion_errors', 0)} | "
                f"total_kafka_publishes={metrics_summary['counters'].get('total_kafka_publishes', 0)} | "
                f"total_kafka_failures={metrics_summary['counters'].get('total_kafka_failures', 0)} | "
                f"total_dead_letters={metrics_summary['counters'].get('total_dead_letter_events', 0)}"
            )

            if overall == HEALTH_STATUS_UNHEALTHY:
                logger.error(f"System health is UNHEALTHY: {health_report}")

        except Exception as e:
            logger.error(f"Service monitor loop encountered an error: {str(e)}")

        _stop_event.wait(timeout=settings.HEALTH_CHECK_INTERVAL_SECONDS)

    logger.info("Service monitor loop stopped")


def startServiceMonitor():
    global _monitor_thread, _stop_event, _monitor_running

    if _monitor_running:
        logger.warning("Service monitor is already running")
        return

    _stop_event.clear()

    _monitor_thread = threading.Thread(
        target=_runMonitorLoop,
        name="garuda-service-monitor",
        daemon=True,
    )
    _monitor_thread.start()
    _monitor_running = True

    logger.info("Service monitor started")


def stopServiceMonitor():
    global _monitor_running

    if not _monitor_running:
        logger.warning("Service monitor is not running")
        return

    _stop_event.set()

    if _monitor_thread is not None:
        _monitor_thread.join(timeout=10)

    _monitor_running = False

    logger.info("Service monitor stopped")


def getLastHealthReport() -> dict:
    return _last_health_report


def isMonitorRunning() -> bool:
    return _monitor_running