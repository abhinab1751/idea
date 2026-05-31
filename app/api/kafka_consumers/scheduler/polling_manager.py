from app.api.kafka_consumers.app_logging.logger import getLogger

logger = getLogger("garuda.scheduler.polling_manager")


def _safeExecute(fn, job_name: str):
    try:
        fn()
    except Exception as e:
        logger.error(f"Polling execution failed: job={job_name} error={str(e)}")


def pollNewsEvents():
    try:
        from app.api.kafka_consumers.ingestion.news_api_producer import execute_news_ingestion_cycle
        logger.info("Polling: NewsAPI ingestion started")
        _safeExecute(
        execute_news_ingestion_cycle,
        "pollNewsEvents"
    )
        logger.info("Polling: NewsAPI ingestion completed")
    except ImportError as e:
        logger.error(f"Polling: NewsAPI producer import failed: {str(e)}")
    except Exception as e:
        logger.error(f"Polling: NewsAPI ingestion error: {str(e)}")


def pollCveEvents():
    try:
        from app.api.kafka_consumers.ingestion.cve_producer import execute_cve_ingestion_cycle
        logger.info("Polling: CVE ingestion started")
        _safeExecute(
    execute_cve_ingestion_cycle,
    "pollCveEvents"
)
        logger.info("Polling: CVE ingestion completed")
    except ImportError as e:
        logger.error(f"Polling: CVE producer import failed: {str(e)}")
    except Exception as e:
        logger.error(f"Polling: CVE ingestion error: {str(e)}")


def pollCisaEvents():
    try:
        from app.api.kafka_consumers.ingestion.cisa_producer import execute_cisa_ingestion_cycle
        logger.info("Polling: CISA ingestion started")
        _safeExecute(execute_cisa_ingestion_cycle, "pollCisaEvents")
        logger.info("Polling: CISA ingestion completed")
    except ImportError as e:
        logger.error(f"Polling: CISA producer import failed: {str(e)}")
    except Exception as e:
        logger.error(f"Polling: CISA ingestion error: {str(e)}")


def pollRssEvents():
    try:
        from app.api.kafka_consumers.ingestion.rss_producer import execute_rss_ingestion_cycle
        logger.info("Polling: RSS ingestion started")
        _safeExecute(
        execute_rss_ingestion_cycle,
        "pollRssEvents"
    )
        logger.info("Polling: RSS ingestion completed")
    except ImportError as e:
        logger.error(f"Polling: RSS producer import failed: {str(e)}")
    except Exception as e:
        logger.error(f"Polling: RSS ingestion error: {str(e)}")


def pollOtxEvents():
    try:
        from app.api.kafka_consumers.ingestion.otx_producer import execute_otx_ingestion_cycle
        logger.info("Polling: OTX ingestion started")
        _safeExecute(execute_otx_ingestion_cycle, "pollOtxEvents")
        logger.info("Polling: OTX ingestion completed")
    except ImportError as e:
        logger.error(f"Polling: OTX producer import failed: {str(e)}")
    except Exception as e:
        logger.error(f"Polling: OTX ingestion error: {str(e)}")


def pollAbuseIpDbEvents():
    try:
        from app.api.kafka_consumers.ingestion.abuseipdb_producer import execute_abuseipdb_ingestion_cycle
        logger.info("Polling: AbuseIPDB ingestion started")
        _safeExecute(execute_abuseipdb_ingestion_cycle, "pollAbuseIpDbEvents")
        logger.info("Polling: AbuseIPDB ingestion completed")
    except ImportError as e:
        logger.error(f"Polling: AbuseIPDB producer import failed: {str(e)}")
    except Exception as e:
        logger.error(f"Polling: AbuseIPDB ingestion error: {str(e)}")


def pollPhishingEvents():
    try:
        from app.api.kafka_consumers.ingestion.phishing_feed_producer import execute_phishing_ingestion_cycle
        logger.info("Polling: Phishing feed ingestion started")
        _safeExecute(execute_phishing_ingestion_cycle, "pollPhishingEvents")
        logger.info("Polling: Phishing feed ingestion completed")
    except ImportError as e:
        logger.error(f"Polling: Phishing producer import failed: {str(e)}")
    except Exception as e:
        logger.error(f"Polling: Phishing ingestion error: {str(e)}")


def runHealthCheckPoll():
    try:
        from app.api.kafka_consumers.monitoring.health_check import runHealthCheck
        logger.info("Polling: Health check started")
        result = runHealthCheck()
        logger.info(f"Polling: Health check completed: overall={result.get('overall_status')}")
    except ImportError as e:
        logger.error(f"Polling: Health check import failed: {str(e)}")
    except Exception as e:
        logger.error(f"Polling: Health check error: {str(e)}")


def resolvePollingJobs() -> dict:
    return {
        "news_job_fn": pollNewsEvents,
        "cve_job_fn": pollCveEvents,
        "cisa_job_fn": pollCisaEvents,
        "rss_job_fn": pollRssEvents,
        "otx_job_fn": pollOtxEvents,
        "abuseipdb_job_fn": pollAbuseIpDbEvents,
        "phishing_job_fn": pollPhishingEvents,
        "health_check_job_fn": runHealthCheckPoll,
    }