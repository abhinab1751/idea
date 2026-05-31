from kafka.admin import KafkaAdminClient, NewTopic
from kafka.errors import TopicAlreadyExistsError, KafkaError
import logging

from app.api.kafka_consumers.app_kafka.kafka_config import load_kafka_config, build_producer_config

logger = logging.getLogger(__name__)

RAW_NEWS_TOPIC = "raw-news-events"
RAW_CVE_TOPIC = "raw-cve-events"
RAW_CISA_TOPIC = "raw-cisa-events"
RAW_PHISHING_TOPIC = "raw-phishing-events"
PARSED_THREAT_TOPIC = "parsed-threat-events"
NORMALIZED_INTELLIGENCE_TOPIC = "normalized-intelligence-events"
CRITICAL_THREAT_TOPIC = "critical-threat-events"
DEAD_LETTER_TOPIC = "dead-letter-events"

ALL_TOPICS = [
    RAW_NEWS_TOPIC,
    RAW_CVE_TOPIC,
    RAW_CISA_TOPIC,
    RAW_PHISHING_TOPIC,
    PARSED_THREAT_TOPIC,
    NORMALIZED_INTELLIGENCE_TOPIC,
    CRITICAL_THREAT_TOPIC,
    DEAD_LETTER_TOPIC,
]

RAW_INGESTION_TOPICS = [
    RAW_NEWS_TOPIC,
    RAW_CVE_TOPIC,
    RAW_CISA_TOPIC,
]

INTELLIGENCE_OUTPUT_TOPICS = [
    PARSED_THREAT_TOPIC,
    NORMALIZED_INTELLIGENCE_TOPIC,
    CRITICAL_THREAT_TOPIC,
]

TOPIC_PARTITIONS: dict[str, int] = {
    RAW_NEWS_TOPIC: 3,
    RAW_CVE_TOPIC: 2,
    RAW_CISA_TOPIC: 2,
    RAW_PHISHING_TOPIC: 3,
    PARSED_THREAT_TOPIC: 3,
    NORMALIZED_INTELLIGENCE_TOPIC: 3,
    CRITICAL_THREAT_TOPIC: 1,
    DEAD_LETTER_TOPIC: 1,
}

TOPIC_REPLICATION_FACTOR: int = 1


def _build_admin_client() -> KafkaAdminClient:
    config = load_kafka_config()
    producer_kwargs = build_producer_config(config)
    return KafkaAdminClient(
        bootstrap_servers=producer_kwargs["bootstrap_servers"],
        security_protocol=producer_kwargs["security_protocol"],
        sasl_mechanism=producer_kwargs["sasl_mechanism"],
        sasl_plain_username=producer_kwargs["sasl_plain_username"],
        sasl_plain_password=producer_kwargs["sasl_plain_password"],
    )


def ensure_topics_exist() -> None:
    admin = _build_admin_client()

    new_topics = [
        NewTopic(
            name=topic,
            num_partitions=TOPIC_PARTITIONS.get(topic, 1),
            replication_factor=TOPIC_REPLICATION_FACTOR,
        )
        for topic in ALL_TOPICS
    ]

    try:
        admin.create_topics(new_topics=new_topics, validate_only=False)
        logger.info("All GARUDA Kafka topics ensured.")
    except TopicAlreadyExistsError:
        logger.info("Topics already exist — skipping creation.")
    except KafkaError as exc:
        logger.error("Failed to ensure Kafka topics: %s", exc)
        raise
    finally:
        admin.close()


def get_topic_for_source(source: str) -> str:
    normalized = source.lower().strip()
    if "cisa" in normalized:
        return RAW_CISA_TOPIC
    if "nvd" in normalized or "cve" in normalized:
        return RAW_CVE_TOPIC
    if "phish" in normalized:
        return RAW_PHISHING_TOPIC
    return RAW_NEWS_TOPIC


def is_valid_topic(topic: str) -> bool:
    return topic in ALL_TOPICS
