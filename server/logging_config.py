"""Настройка логирования для сервера ClipSync."""

import logging
import time
from fastapi import Request

LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging(level: str = "INFO", logger_name: str = "server") -> logging.Logger:
    """Настраивает логирование для сервера."""
    log_level = getattr(logging, level.upper(), logging.INFO)
    root = logging.getLogger()
    root.setLevel(log_level)
    if not root.handlers:
        handler = logging.StreamHandler()
        handler.setLevel(log_level)
        handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT))
        root.addHandler(handler)
    logger = logging.getLogger(logger_name)
    logger.setLevel(log_level)
    return logger


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger("server." + name)


async def log_requests(request: Request, call_next):
    """Middleware: лог каждого запроса (method, path, status, duration)."""
    logger = get_logger("http")
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000
    logger.info(
        "%s %s -> %s (%.1f ms)",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    return response
