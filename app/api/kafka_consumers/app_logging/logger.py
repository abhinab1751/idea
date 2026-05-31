import logging
import os
from logging.handlers import RotatingFileHandler

from app.api.kafka_consumers.config.constants import (
    LOG_FORMAT,
    LOG_DATE_FORMAT,
    INGESTION_LOG_FILE,
    KAFKA_LOG_FILE,
    ERROR_LOG_FILE,
)
from app.api.kafka_consumers.config.settings import settings

_initialized_loggers = {}


def _ensureLogDirectories():
    for log_file in [INGESTION_LOG_FILE, KAFKA_LOG_FILE, ERROR_LOG_FILE]:
        directory = os.path.dirname(log_file)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)


def _buildFileHandler(log_file: str, level: int) -> RotatingFileHandler:
    handler = RotatingFileHandler(
        log_file,
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    handler.setLevel(level)
    handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=LOG_DATE_FORMAT))
    return handler


def _buildConsoleHandler(level: int) -> logging.StreamHandler:
    handler = logging.StreamHandler()
    handler.setLevel(level)
    handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=LOG_DATE_FORMAT))
    return handler


def setupLogger(name: str) -> logging.Logger:
    global _initialized_loggers

    if name in _initialized_loggers:
        return _initialized_loggers[name]

    _ensureLogDirectories()

    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    logger = logging.getLogger(name)
    logger.setLevel(log_level)

    if logger.hasHandlers():
        logger.handlers.clear()

    logger.addHandler(_buildConsoleHandler(log_level))

    if "kafka" in name.lower():
        logger.addHandler(_buildFileHandler(KAFKA_LOG_FILE, log_level))
    elif "error" in name.lower():
        logger.addHandler(_buildFileHandler(ERROR_LOG_FILE, logging.ERROR))
    else:
        logger.addHandler(_buildFileHandler(INGESTION_LOG_FILE, log_level))

    logger.addHandler(_buildFileHandler(ERROR_LOG_FILE, logging.ERROR))

    logger.propagate = False

    _initialized_loggers[name] = logger

    return logger


def get_logger(name: str) -> logging.Logger:
    return setupLogger(name)


def getLogger(name: str) -> logging.Logger:
    return get_logger(name)