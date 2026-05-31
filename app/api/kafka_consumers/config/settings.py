import os
from dotenv import load_dotenv

load_dotenv("config/.env")


class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "GARUDA-Member3-StreamEngine")
    APP_ENV: str = os.getenv("APP_ENV", "development")
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

    KAFKA_BOOTSTRAP_SERVERS: str = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    KAFKA_CONSUMER_GROUP: str = os.getenv("KAFKA_CONSUMER_GROUP", "garuda-stream-consumer-group")
    KAFKA_AUTO_OFFSET_RESET: str = os.getenv("KAFKA_AUTO_OFFSET_RESET", "earliest")
    KAFKA_ENABLE_AUTO_COMMIT: bool = os.getenv("KAFKA_ENABLE_AUTO_COMMIT", "true").lower() == "true"
    KAFKA_REQUEST_TIMEOUT_MS: int = int(os.getenv("KAFKA_REQUEST_TIMEOUT_MS", "30000"))
    KAFKA_RETRY_BACKOFF_MS: int = int(os.getenv("KAFKA_RETRY_BACKOFF_MS", "500"))

    NEWS_API_KEY: str = os.getenv("NEWS_API_KEY", "")
    NVD_API_KEY: str = os.getenv("NVD_API_KEY", "")
    OTX_API_KEY: str = os.getenv("OTX_API_KEY", "")
    ABUSEIPDB_API_KEY: str = os.getenv("ABUSEIPDB_API_KEY", "")

    NEWS_API_BASE_URL: str = os.getenv("NEWS_API_BASE_URL", "https://newsapi.org/v2")
    NVD_BASE_URL: str = os.getenv("NVD_BASE_URL", "https://services.nvd.nist.gov/rest/json/cves/2.0")
    CISA_KEV_URL: str = os.getenv("CISA_KEV_URL", "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json")
    OTX_BASE_URL: str = os.getenv("OTX_BASE_URL", "https://otx.alienvault.com/api/v1")
    ABUSEIPDB_BASE_URL: str = os.getenv("ABUSEIPDB_BASE_URL", "https://api.abuseipdb.com/api/v2")
    OPENPHISH_FEED_URL: str = os.getenv("OPENPHISH_FEED_URL", "https://openphish.com/feed.txt")

    SCHEDULER_NEWS_INTERVAL_SECONDS: int = int(os.getenv("SCHEDULER_NEWS_INTERVAL_SECONDS", "300"))
    SCHEDULER_CVE_INTERVAL_SECONDS: int = int(os.getenv("SCHEDULER_CVE_INTERVAL_SECONDS", "600"))
    SCHEDULER_CISA_INTERVAL_SECONDS: int = int(os.getenv("SCHEDULER_CISA_INTERVAL_SECONDS", "900"))
    SCHEDULER_RSS_INTERVAL_SECONDS: int = int(os.getenv("SCHEDULER_RSS_INTERVAL_SECONDS", "300"))
    SCHEDULER_OTX_INTERVAL_SECONDS: int = int(os.getenv("SCHEDULER_OTX_INTERVAL_SECONDS", "600"))
    SCHEDULER_ABUSEIPDB_INTERVAL_SECONDS: int = int(os.getenv("SCHEDULER_ABUSEIPDB_INTERVAL_SECONDS", "600"))
    SCHEDULER_PHISHING_INTERVAL_SECONDS: int = int(os.getenv("SCHEDULER_PHISHING_INTERVAL_SECONDS", "300"))

    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_DIR: str = os.getenv("LOG_DIR", "logging")

    HEALTH_CHECK_INTERVAL_SECONDS: int = int(os.getenv("HEALTH_CHECK_INTERVAL_SECONDS", "60"))
    METRICS_ENABLED: bool = os.getenv("METRICS_ENABLED", "true").lower() == "true"

    DEDUPLICATION_WINDOW_SECONDS: int = int(os.getenv("DEDUPLICATION_WINDOW_SECONDS", "3600"))
    MAX_DEAD_LETTER_RETRIES: int = int(os.getenv("MAX_DEAD_LETTER_RETRIES", "3"))


settings = Settings()