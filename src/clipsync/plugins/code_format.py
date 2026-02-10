"""Плагин: автоформатирование кода (определение языка по расширению/содержимому)."""

import re
from typing import Optional

from clipsync.plugins.base import ClipPlugin, PluginResult
from clipsync.plugins import register_plugin


@register_plugin
class CodeFormatPlugin(ClipPlugin):
    """Добавляет обёртку с указанием языка для Markdown (```lang) или просто подсветку границ."""

    name = "code_format"
    description = "Обёртка кода в Markdown-блок с автоопределением языка"

    # Простые эвристики по началу строки/ключевым словам
    LANGUAGE_HINTS = [
        (r"\b(def |class |import |from .* import)\b", "python"),
        (r"\b(function |const |let |=>)\b", "javascript"),
        (r"\b(func |package |import \")", "go"),
        (r"<\?php|\$[a-z_]+\s*=", "php"),
        (r"\b(fn |impl |pub |let mut )\b", "rust"),
        (r"^#include\s*<", "c"),
        (r"^#include\s*\"" , "c"),
        (r"\b(public|private|class|interface)\s+\w+", "java"),
        (r"^<\?xml", "xml"),
        (r"^\{.*\"\w+\":\s*", "json"),
        (r"^---\s*$", "yaml"),
    ]

    async def process(self, text: str, mime_type: Optional[str] = None, **kwargs) -> PluginResult:
        if not text or not text.strip():
            return PluginResult(success=False, text=text, error="Пустой ввод")
        stripped = text.strip()
        lang = self._detect_language(stripped, mime_type)
        wrapped = f"```{lang}\n{stripped}\n```"
        return PluginResult(success=True, text=wrapped)

    def _detect_language(self, text: str, mime_type: Optional[str]) -> str:
        if mime_type:
            if "json" in mime_type:
                return "json"
            if "xml" in mime_type:
                return "xml"
            if "python" in mime_type or "x-python" in mime_type:
                return "python"
        for pattern, lang in self.LANGUAGE_HINTS:
            if re.search(pattern, text[:2000]):
                return lang
        return "text"
