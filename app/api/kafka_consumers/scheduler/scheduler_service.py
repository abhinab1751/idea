import threading
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.events import EVENT_JOB_ERROR, EVENT_JOB_EXECUTED

from app.api.kafka_consumers.config.settings import settings
from app.api.kafka_consumers.config.constants import (
    SCHEDULER_JOB_NEWS,
    SCHEDULER_JOB_CVE,
    SCHEDULER_JOB_CISA,
    SCHEDULER_JOB_RSS,
    SCHEDULER_JOB_OTX,
    SCHEDULER_JOB_ABUSEIPDB,
    SCHEDULER_JOB_PHISHING,
    SCHEDULER_JOB_HEALTH_CHECK,
)
from app.api.kafka_consumers.monitoring.metrics import incrementCounter, recordIngestionError
from app.api.kafka_consumers.app_logging.logger import getLogger

logger = getLogger("garuda.scheduler.scheduler_service")

_scheduler = None
_scheduler_lock = threading.Lock()
_scheduler_running = False


def _onJobExecuted(event):
    job_id = event.job_id
    logger.info(f"Scheduler job executed successfully: job_id={job_id}")
    incrementCounter(f"scheduler_job_success_{job_id}")


def _onJobError(event):
    job_id = event.job_id
    exception = event.exception
    logger.error(f"Scheduler job failed: job_id={job_id} error={str(exception)}")
    incrementCounter(f"scheduler_job_error_{job_id}")


def _safeJobWrapper(job_fn, source_name: str):
    def wrapper():
        try:
            job_fn()
        except Exception as e:
            logger.error(f"Job execution error: source={source_name} error={str(e)}")
            recordIngestionError(source_name)
    return wrapper


def startScheduler(
    news_job_fn=None,
    cve_job_fn=None,
    cisa_job_fn=None,
    rss_job_fn=None,
    otx_job_fn=None,
    abuseipdb_job_fn=None,
    phishing_job_fn=None,
    health_check_job_fn=None,
):
    global _scheduler, _scheduler_running

    with _scheduler_lock:
        if _scheduler_running:
            logger.warning("Scheduler is already running")
            return

        _scheduler = BackgroundScheduler(
            job_defaults={
                "coalesce": True,
                "max_instances": 1,
                "misfire_grace_time": 60,
            }
        )

        _scheduler.add_listener(_onJobExecuted, EVENT_JOB_EXECUTED)
        _scheduler.add_listener(_onJobError, EVENT_JOB_ERROR)

        if news_job_fn:
            _scheduler.add_job(
                _safeJobWrapper(news_job_fn, "newsapi"),
                "interval",
                seconds=settings.SCHEDULER_NEWS_INTERVAL_SECONDS,
                id=SCHEDULER_JOB_NEWS,
                name=SCHEDULER_JOB_NEWS,
            )
            logger.info(f"Registered job: {SCHEDULER_JOB_NEWS} every {settings.SCHEDULER_NEWS_INTERVAL_SECONDS}s")

        if cve_job_fn:
            _scheduler.add_job(
                _safeJobWrapper(cve_job_fn, "nvd"),
                "interval",
                seconds=settings.SCHEDULER_CVE_INTERVAL_SECONDS,
                id=SCHEDULER_JOB_CVE,
                name=SCHEDULER_JOB_CVE,
            )
            logger.info(f"Registered job: {SCHEDULER_JOB_CVE} every {settings.SCHEDULER_CVE_INTERVAL_SECONDS}s")

        if cisa_job_fn:
            _scheduler.add_job(
                _safeJobWrapper(cisa_job_fn, "cisa"),
                "interval",
                seconds=settings.SCHEDULER_CISA_INTERVAL_SECONDS,
                id=SCHEDULER_JOB_CISA,
                name=SCHEDULER_JOB_CISA,
            )
            logger.info(f"Registered job: {SCHEDULER_JOB_CISA} every {settings.SCHEDULER_CISA_INTERVAL_SECONDS}s")

        if rss_job_fn:
            _scheduler.add_job(
                _safeJobWrapper(rss_job_fn, "rss"),
                "interval",
                seconds=settings.SCHEDULER_RSS_INTERVAL_SECONDS,
                id=SCHEDULER_JOB_RSS,
                name=SCHEDULER_JOB_RSS,
            )
            logger.info(f"Registered job: {SCHEDULER_JOB_RSS} every {settings.SCHEDULER_RSS_INTERVAL_SECONDS}s")

        if otx_job_fn:
            _scheduler.add_job(
                _safeJobWrapper(otx_job_fn, "otx"),
                "interval",
                seconds=settings.SCHEDULER_OTX_INTERVAL_SECONDS,
                id=SCHEDULER_JOB_OTX,
                name=SCHEDULER_JOB_OTX,
            )
            logger.info(f"Registered job: {SCHEDULER_JOB_OTX} every {settings.SCHEDULER_OTX_INTERVAL_SECONDS}s")

        if abuseipdb_job_fn:
            _scheduler.add_job(
                _safeJobWrapper(abuseipdb_job_fn, "abuseipdb"),
                "interval",
                seconds=settings.SCHEDULER_ABUSEIPDB_INTERVAL_SECONDS,
                id=SCHEDULER_JOB_ABUSEIPDB,
                name=SCHEDULER_JOB_ABUSEIPDB,
            )
            logger.info(f"Registered job: {SCHEDULER_JOB_ABUSEIPDB} every {settings.SCHEDULER_ABUSEIPDB_INTERVAL_SECONDS}s")

        if phishing_job_fn:
            _scheduler.add_job(
                _safeJobWrapper(phishing_job_fn, "openphish"),
                "interval",
                seconds=settings.SCHEDULER_PHISHING_INTERVAL_SECONDS,
                id=SCHEDULER_JOB_PHISHING,
                name=SCHEDULER_JOB_PHISHING,
            )
            logger.info(f"Registered job: {SCHEDULER_JOB_PHISHING} every {settings.SCHEDULER_PHISHING_INTERVAL_SECONDS}s")

        if health_check_job_fn:
            _scheduler.add_job(
                _safeJobWrapper(health_check_job_fn, "health_check"),
                "interval",
                seconds=settings.HEALTH_CHECK_INTERVAL_SECONDS,
                id=SCHEDULER_JOB_HEALTH_CHECK,
                name=SCHEDULER_JOB_HEALTH_CHECK,
            )
            logger.info(f"Registered job: {SCHEDULER_JOB_HEALTH_CHECK} every {settings.HEALTH_CHECK_INTERVAL_SECONDS}s")

        _scheduler.start()
        _scheduler_running = True
        logger.info("Scheduler started successfully")


def stopScheduler():
    global _scheduler_running

    with _scheduler_lock:
        if not _scheduler_running:
            logger.warning("Scheduler is not running")
            return

        try:
            if _scheduler is not None:
                _scheduler.shutdown(wait=False)
            _scheduler_running = False
            logger.info("Scheduler stopped successfully")
        except Exception as e:
            logger.error(f"Scheduler shutdown error: {str(e)}")


def getSchedulerStatus() -> dict:
    with _scheduler_lock:
        if not _scheduler_running or _scheduler is None:
            return {"running": False, "jobs": []}

        jobs = []
        for job in _scheduler.get_jobs():
            jobs.append({
                "job_id": job.id,
                "name": job.name,
                "next_run_time": str(job.next_run_time) if job.next_run_time else None,
            })

        return {"running": _scheduler_running, "jobs": jobs}


def isSchedulerRunning() -> bool:
    return _scheduler_running