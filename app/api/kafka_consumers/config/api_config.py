from app.api.kafka_consumers.config.settings import settings

NEWS_API_CONFIG = {
    "base_url": settings.NEWS_API_BASE_URL,
    "api_key": settings.NEWS_API_KEY,
    "endpoints": {
        "everything": "/everything",
        "top_headlines": "/top-headlines",
    },
    "default_params": {
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": 50,
        "q": "cyberattack OR ransomware OR vulnerability OR breach OR malware OR phishing OR exploit",
    },
    "timeout_seconds": 15,
}

NVD_API_CONFIG = {
    "base_url": settings.NVD_BASE_URL,
    "api_key": settings.NVD_API_KEY,
    "default_params": {
        "resultsPerPage": 50,
        "startIndex": 0,
    },
    "timeout_seconds": 20,
}

CISA_API_CONFIG = {
    "feed_url": settings.CISA_KEV_URL,
    "timeout_seconds": 15,
}

OTX_API_CONFIG = {
    "base_url": settings.OTX_BASE_URL,
    "api_key": settings.OTX_API_KEY,
    "endpoints": {
        "subscribed": "/pulses/subscribed",
        "activity": "/pulses/activity",
    },
    "default_params": {
        "limit": 50,
    },
    "timeout_seconds": 15,
}

ABUSEIPDB_API_CONFIG = {
    "base_url": settings.ABUSEIPDB_BASE_URL,
    "api_key": settings.ABUSEIPDB_API_KEY,
    "endpoints": {
        "blacklist": "/blacklist",
    },
    "default_params": {
        "confidenceMinimum": 90,
        "limit": 100,
    },
    "timeout_seconds": 15,
}

OPENPHISH_API_CONFIG = {
    "feed_url": settings.OPENPHISH_FEED_URL,
    "timeout_seconds": 15,
}

RSS_FEED_URLS = [
    "https://feeds.feedburner.com/TheHackersNews",
    "https://www.bleepingcomputer.com/feed/",
    "https://threatpost.com/feed/",
    "https://www.darkreading.com/rss.xml",
    "https://krebsonsecurity.com/feed/",
]

RSS_API_CONFIG = {
    "feed_urls": RSS_FEED_URLS,
    "timeout_seconds": 15,
    "max_entries_per_feed": 20,
}

API_RETRY_CONFIG = {
    "max_retries": 3,
    "backoff_factor": 2,
    "retry_on_status_codes": [429, 500, 502, 503, 504],
}