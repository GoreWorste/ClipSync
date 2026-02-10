"""Настройка логирования для клиента ClipSync."""

import logging
import sys
from pathlib import Path
from typing import Optional


# Формат: время, уровень, логгер, сообщение
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging(
    level: str = "INFO",
    log_file: Optional[Path] = None,
    logger_name: str = "clipsync",
) -> logging.Logger:
    """
    Настраивает корневой логгер и возвращает логгер для пакета.
    level: DEBUG, INFO, WARNING, ERROR, CRITICAL
    log_file: если задан, логи дублируются в файл.
    """
    log_level = getattr(logging, level.upper(), logging.INFO)
    root = logging.getLogger()
    root.setLevel(log_level)

    # Один handler уже может быть (например от приложения)
    if not root.handlers:
        handler = logging.StreamHandler(sys.stderr)
        handler.setLevel(log_level)
        handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT))
        root.addHandler(handler)

    if log_file:
        log_file = Path(log_file)
        log_file.parent.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setLevel(log_level)
        fh.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT))
        root.addHandler(fh)

    logger = logging.getLogger(logger_name)
    logger.setLevel(log_level)
    return logger


def get_logger(name: str) -> logging.Logger:
    """Вернуть логгер с именем clipsync.name (например clipsync.service)."""
    return logging.getLogger("clipsync." + name)
