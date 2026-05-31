import time
import threading
from collections import defaultdict

from app.api.kafka_consumers.app_logging.logger import getLogger

logger = getLogger("garuda.monitoring.metrics")

_lock = threading.Lock()

_counters = defaultdict(int)
_gauges = defaultdict(float)
_timings = defaultdict(list)
_ingestion_counts = defaultdict(int)
_error_counts = defaultdict(int)
_kafka_publish_counts = defaultdict(int)
_kafka_failure_counts = defaultdict(int)


def incrementCounter(metric_name: str, value: int = 1):
    with _lock:
        _counters[metric_name] += value


def setGauge(metric_name: str, value: float):
    with _lock:
        _gauges[metric_name] = value


def recordTiming(metric_name: str, duration_seconds: float):
    with _lock:
        _timings[metric_name].append(duration_seconds)
        if len(_timings[metric_name]) > 1000:
            _timings[metric_name] = _timings[metric_name][-1000:]


def recordIngestionEvent(source: str):
    with _lock:
        _ingestion_counts[source] += 1
        _counters["total_ingested_events"] += 1
    logger.info(f"Ingestion recorded: source={source}")


def recordIngestionError(source: str):
    with _lock:
        _error_counts[source] += 1
        _counters["total_ingestion_errors"] += 1
    logger.warning(f"Ingestion error recorded: source={source}")


def recordKafkaPublish(topic: str):
    with _lock:
        _kafka_publish_counts[topic] += 1
        _counters["total_kafka_publishes"] += 1


def recordKafkaFailure(topic: str):
    with _lock:
        _kafka_failure_counts[topic] += 1
        _counters["total_kafka_failures"] += 1
    logger.warning(f"Kafka publish failure recorded: topic={topic}")


def recordDeduplicationDrop():
    with _lock:
        _counters["total_deduplicated_drops"] += 1


def recordDeadLetterEvent():
    with _lock:
        _counters["total_dead_letter_events"] += 1


def recordNormalizationSuccess():
    with _lock:
        _counters["total_normalization_success"] += 1


def recordNormalizationFailure():
    with _lock:
        _counters["total_normalization_failures"] += 1


def getCounter(metric_name: str) -> int:
    with _lock:
        return _counters.get(metric_name, 0)


def getGauge(metric_name: str) -> float:
    with _lock:
        return _gauges.get(metric_name, 0.0)


def getAverageTiming(metric_name: str) -> float:
    with _lock:
        timings = _timings.get(metric_name, [])
        if not timings:
            return 0.0
        return round(sum(timings) / len(timings), 4)


def getMetricsSummary() -> dict:
    with _lock:
        return {
            "counters": dict(_counters),
            "gauges": dict(_gauges),
            "ingestion_counts_by_source": dict(_ingestion_counts),
            "error_counts_by_source": dict(_error_counts),
            "kafka_publish_counts_by_topic": dict(_kafka_publish_counts),
            "kafka_failure_counts_by_topic": dict(_kafka_failure_counts),
            "average_timings": {
                metric: round(sum(timings) / len(timings), 4)
                for metric, timings in _timings.items()
                if timings
            },
            "snapshot_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }


def resetMetrics():
    with _lock:
        _counters.clear()
        _gauges.clear()
        _timings.clear()
        _ingestion_counts.clear()
        _error_counts.clear()
        _kafka_publish_counts.clear()
        _kafka_failure_counts.clear()
    logger.info("Metrics reset completed")


def initializeMonitoring():
    logger.info("Monitoring metrics layer initialized")