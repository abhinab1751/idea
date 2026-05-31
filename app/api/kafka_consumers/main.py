import sys
import time
import signal
import threading

from app.api.kafka_consumers.consumers.vendor_risk_producer import run_vendor_risk_producer
from app.api.kafka_consumers.config.settings import settings
from app.api.kafka_consumers.app_logging.logger import getLogger, setupLogger
from app.api.kafka_consumers.monitoring.metrics import initializeMonitoring
from app.api.kafka_consumers.monitoring.service_monitor import startServiceMonitor, stopServiceMonitor
from app.api.kafka_consumers.scheduler.scheduler_service import startScheduler, stopScheduler, isSchedulerRunning
from app.api.kafka_consumers.consumers.raw_event_consumer import run_raw_event_consumer
from app.api.kafka_consumers.scheduler.polling_manager import resolvePollingJobs
from app.api.kafka_consumers.consumers.vendor_risk_producer import run_vendor_risk_producer

logger = getLogger("garuda.main")

_shutdown_event = threading.Event()


def loadEnvironmentSettings():
    logger.info(f"Environment loaded: app={settings.APP_NAME} env={settings.APP_ENV} debug={settings.DEBUG}")


def initializeLogging():
    setupLogger("garuda.main")
    setupLogger("garuda.scheduler")
    setupLogger("garuda.monitoring")
    setupLogger("garuda.kafka")
    setupLogger("garuda.ingestion")
    setupLogger("garuda.parsing")
    setupLogger("garuda.scoring")
    setupLogger("garuda.normalization")
    setupLogger("garuda.deduplication")
    setupLogger("garuda.correlation")
    logger.info("Logging layer initialized")


def initializeKafka() -> bool:
    try:
        from kafka import KafkaProducer
        from kafka.errors import KafkaError
        producer = KafkaProducer(
            bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
            request_timeout_ms=5000,
        )
        producer.close()
        logger.info(f"Kafka connectivity verified: bootstrap_servers={settings.KAFKA_BOOTSTRAP_SERVERS}")
        return True
    except Exception as e:
        logger.warning(f"Kafka unavailable at startup: {str(e)} — system will continue in degraded mode")
        return False

def startConsumerWorkers():

    consumer_thread = threading.Thread(
        target=run_raw_event_consumer,
        daemon=True,
        name="raw-event-consumer",
    )

    consumer_thread.start()
    vendor_risk_thread = threading.Thread(
    target=run_vendor_risk_producer,
    daemon=True,
    name="vendor-risk-producer",
    )

    vendor_risk_thread.start()

    logger.info("Raw event consumer worker started")
def startServices():
    logger.info("Starting GARUDA Member 3 Stream Engine services")

    initializeMonitoring()
    logger.info("Monitoring layer initialized")

    startServiceMonitor()
    logger.info("Service monitor started")

    polling_jobs = resolvePollingJobs()
    startScheduler(**polling_jobs)
    logger.info("Scheduler started with all polling jobs")
    startConsumerWorkers()


def runHealthCheck():
    try:
        from app.api.kafka_consumers.monitoring.health_check import runHealthCheck as executeHealthCheck
        result = executeHealthCheck()
        logger.info(f"Startup health check: overall={result.get('overall_status')}")
    except Exception as e:
        logger.warning(f"Startup health check failed: {str(e)}")


def gracefulShutdown(signum, frame):
    logger.info(f"Shutdown signal received: signal={signum}")
    _shutdown_event.set()


def shutdown():
    logger.info("Initiating graceful shutdown")

    try:
        stopScheduler()
        logger.info("Scheduler stopped")
    except Exception as e:
        logger.error(f"Scheduler shutdown error: {str(e)}")

    try:
        stopServiceMonitor()
        logger.info("Service monitor stopped")
    except Exception as e:
        logger.error(f"Service monitor shutdown error: {str(e)}")

    logger.info("GARUDA Member 3 Stream Engine shutdown complete")


def main():
    logger.info("=" * 60)
    logger.info("GARUDA Member 3 — Stream Engine Starting")
    logger.info("=" * 60)

    loadEnvironmentSettings()
    initializeLogging()

    kafka_available = initializeKafka()

    if not kafka_available:
        logger.warning("Starting in degraded mode — Kafka unavailable")

    runHealthCheck()
    startServices()

    signal.signal(signal.SIGINT, gracefulShutdown)
    signal.signal(signal.SIGTERM, gracefulShutdown)

    logger.info("GARUDA Member 3 Stream Engine is running")
    logger.info(f"Kafka bootstrap servers: {settings.KAFKA_BOOTSTRAP_SERVERS}")
    logger.info(f"Scheduler running: {isSchedulerRunning()}")
    logger.info("Press Ctrl+C to stop")

    try:
        while not _shutdown_event.is_set():
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("KeyboardInterrupt received")

    shutdown()
    sys.exit(0)


if __name__ == "__main__":
    main()