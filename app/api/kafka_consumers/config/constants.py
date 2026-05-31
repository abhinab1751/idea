KAFKA_TOPIC_RAW_NEWS = "raw-news-events"
KAFKA_TOPIC_RAW_CVE = "raw-cve-events"
KAFKA_TOPIC_RAW_CISA = "raw-cisa-events"
KAFKA_TOPIC_PARSED_THREATS = "parsed-threat-events"
KAFKA_TOPIC_NORMALIZED_INTELLIGENCE = "normalized-intelligence-events"
KAFKA_TOPIC_CRITICAL_THREATS = "critical-threat-events"
KAFKA_TOPIC_DEAD_LETTER = "dead-letter-events"
KAFKA_TOPIC_RAW_PHISHING = "raw-phishing-events"

SEVERITY_CRITICAL = "CRITICAL"
SEVERITY_HIGH = "HIGH"
SEVERITY_MEDIUM = "MEDIUM"
SEVERITY_LOW = "LOW"
SEVERITY_INFO = "INFO"

SEVERITY_LEVELS = [
    SEVERITY_CRITICAL,
    SEVERITY_HIGH,
    SEVERITY_MEDIUM,
    SEVERITY_LOW,
    SEVERITY_INFO,
]

SEVERITY_SCORE_MAP = {
    SEVERITY_CRITICAL: (9.0, 10.0),
    SEVERITY_HIGH: (7.0, 8.9),
    SEVERITY_MEDIUM: (4.0, 6.9),
    SEVERITY_LOW: (1.0, 3.9),
    SEVERITY_INFO: (0.0, 0.9),
}

EVENT_TYPE_CVE = "CVE"
EVENT_TYPE_NEWS = "NEWS"
EVENT_TYPE_CISA = "CISA"
EVENT_TYPE_PHISHING = "PHISHING"
EVENT_TYPE_OTX = "OTX"
EVENT_TYPE_ABUSEIPDB = "ABUSEIPDB"
EVENT_TYPE_RSS = "RSS"

EVENT_TYPES = [
    EVENT_TYPE_CVE,
    EVENT_TYPE_NEWS,
    EVENT_TYPE_CISA,
    EVENT_TYPE_PHISHING,
    EVENT_TYPE_OTX,
    EVENT_TYPE_ABUSEIPDB,
    EVENT_TYPE_RSS,
]

SOURCE_NEWSAPI = "newsapi"
SOURCE_NVD = "nvd"
SOURCE_CISA = "cisa"
SOURCE_OTX = "otx"
SOURCE_ABUSEIPDB = "abuseipdb"
SOURCE_OPENPHISH = "openphish"
SOURCE_RSS = "rss"
NEWS_API_CONFIG = {
    "base_url": "https://newsapi.org/v2",
    "timeout": 15,
    "language": "en",
    "page_size": 50,
}

SCHEMA_VERSION = "1.0.0"

EVENT_SCHEMA_FIELDS = [
    "event_id",
    "vendor",
    "event_type",
    "severity",
    "risk_score",
    "confidence_score",
    "source",
    "timestamp",
]

CRITICAL_RISK_SCORE_THRESHOLD = 9.0
HIGH_RISK_SCORE_THRESHOLD = 7.0

DEFAULT_CONFIDENCE_SCORE = 0.5
DEFAULT_RISK_SCORE = 0.0

SCHEDULER_JOB_NEWS = "job_news_ingestion"
SCHEDULER_JOB_CVE = "job_cve_ingestion"
SCHEDULER_JOB_CISA = "job_cisa_ingestion"
SCHEDULER_JOB_RSS = "job_rss_ingestion"
SCHEDULER_JOB_OTX = "job_otx_ingestion"
SCHEDULER_JOB_ABUSEIPDB = "job_abuseipdb_ingestion"
SCHEDULER_JOB_PHISHING = "job_phishing_ingestion"
SCHEDULER_JOB_HEALTH_CHECK = "job_health_check"

HEALTH_STATUS_HEALTHY = "healthy"
HEALTH_STATUS_DEGRADED = "degraded"
HEALTH_STATUS_UNHEALTHY = "unhealthy"

LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

INGESTION_LOG_FILE = "logging/ingestion_logs/ingestion.log"
KAFKA_LOG_FILE = "logging/kafka_logs/kafka.log"
ERROR_LOG_FILE = "logging/error_logs/error.log"
KAFKA_TOPIC_RAW_NEWS = "raw-news-events"
KAFKA_TOPIC_RAW_CVE = "raw-cve-events"
KAFKA_TOPIC_RAW_CISA = "raw-cisa-events"
KAFKA_TOPIC_PARSED_THREATS = "parsed-threat-events"
KAFKA_TOPIC_NORMALIZED_INTELLIGENCE = "normalized-intelligence-events"
KAFKA_TOPIC_CRITICAL_THREATS = "critical-threat-events"
KAFKA_TOPIC_DEAD_LETTER = "dead-letter-events"
KAFKA_TOPIC_RAW_PHISHING = "raw-phishing-events"

SEVERITY_CRITICAL = "CRITICAL"
SEVERITY_HIGH = "HIGH"
SEVERITY_MEDIUM = "MEDIUM"
SEVERITY_LOW = "LOW"
SEVERITY_INFO = "INFO"

SEVERITY_LEVELS = [
    SEVERITY_CRITICAL,
    SEVERITY_HIGH,
    SEVERITY_MEDIUM,
    SEVERITY_LOW,
    SEVERITY_INFO,
]

SEVERITY_SCORE_MAP = {
    SEVERITY_CRITICAL: (9.0, 10.0),
    SEVERITY_HIGH: (7.0, 8.9),
    SEVERITY_MEDIUM: (4.0, 6.9),
    SEVERITY_LOW: (1.0, 3.9),
    SEVERITY_INFO: (0.0, 0.9),
}

EVENT_TYPE_CVE = "CVE"
EVENT_TYPE_NEWS = "NEWS"
EVENT_TYPE_CISA = "CISA"
EVENT_TYPE_PHISHING = "PHISHING"
EVENT_TYPE_OTX = "OTX"
EVENT_TYPE_ABUSEIPDB = "ABUSEIPDB"
EVENT_TYPE_RSS = "RSS"

EVENT_TYPES = [
    EVENT_TYPE_CVE,
    EVENT_TYPE_NEWS,
    EVENT_TYPE_CISA,
    EVENT_TYPE_PHISHING,
    EVENT_TYPE_OTX,
    EVENT_TYPE_ABUSEIPDB,
    EVENT_TYPE_RSS,
]

SOURCE_NEWSAPI = "newsapi"
SOURCE_NVD = "nvd"
SOURCE_CISA = "cisa"
SOURCE_OTX = "otx"
SOURCE_ABUSEIPDB = "abuseipdb"
SOURCE_OPENPHISH = "openphish"
SOURCE_RSS = "rss"
NEWS_API_CONFIG = {
    "base_url": "https://newsapi.org/v2",
    "timeout": 15,
    "language": "en",
    "page_size": 50,
}

SCHEMA_VERSION = "1.0.0"

EVENT_SCHEMA_FIELDS = [
    "event_id",
    "vendor",
    "event_type",
    "severity",
    "risk_score",
    "confidence_score",
    "source",
    "timestamp",
]

CRITICAL_RISK_SCORE_THRESHOLD = 9.0
HIGH_RISK_SCORE_THRESHOLD = 7.0

DEFAULT_CONFIDENCE_SCORE = 0.5
DEFAULT_RISK_SCORE = 0.0

SCHEDULER_JOB_NEWS = "job_news_ingestion"
SCHEDULER_JOB_CVE = "job_cve_ingestion"
SCHEDULER_JOB_CISA = "job_cisa_ingestion"
SCHEDULER_JOB_RSS = "job_rss_ingestion"
SCHEDULER_JOB_OTX = "job_otx_ingestion"
SCHEDULER_JOB_ABUSEIPDB = "job_abuseipdb_ingestion"
SCHEDULER_JOB_PHISHING = "job_phishing_ingestion"
SCHEDULER_JOB_HEALTH_CHECK = "job_health_check"

HEALTH_STATUS_HEALTHY = "healthy"
HEALTH_STATUS_DEGRADED = "degraded"
HEALTH_STATUS_UNHEALTHY = "unhealthy"

LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

INGESTION_LOG_FILE = "logging/ingestion_logs/ingestion.log"
KAFKA_LOG_FILE = "logging/kafka_logs/kafka.log"
ERROR_LOG_FILE = "logging/error_logs/error.log"