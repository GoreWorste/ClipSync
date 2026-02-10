"""Базовый класс плагина."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class PluginResult:
    """Результат обработки плагином."""
    success: bool
    text: str
    error: Optional[str] = None


class ClipPlugin(ABC):
    """Плагин для обработки текста клипа (форматирование, перевод, ссылки и т.д.)."""

    name: str = "base"
    description: str = ""

    @abstractmethod
    async def process(self, text: str, mime_type: Optional[str] = None, **kwargs) -> PluginResult:
        """Обработать текст и вернуть результат."""
        ...
