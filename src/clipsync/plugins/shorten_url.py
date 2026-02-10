"""Плагин: сокращение ссылок (интеграция с bit.ly или аналог)."""

import re
from typing import Optional

from clipsync.plugins.base import ClipPlugin, PluginResult
from clipsync.plugins import register_plugin


URL_PATTERN = re.compile(
    r"https?://[^\s<>\"']+",
    re.IGNORECASE,
)


@register_plugin
class ShortenUrlPlugin(ClipPlugin):
    """
    Находит URL в тексте и заменяет на короткие (через API).
    Для работы нужна переменная окружения BITLY_TOKEN или CLIPSYNC_BITLY_TOKEN.
    """
    name = "shorten_url"
    description = "Сокращение ссылок (bit.ly)"

    async def process(self, text: str, mime_type: Optional[str] = None, **kwargs) -> PluginResult:
        if not text or not text.strip():
            return PluginResult(success=False, text=text, error="Пустой ввод")
        urls = URL_PATTERN.findall(text)
        if not urls:
            return PluginResult(success=False, text=text, error="URL не найдены")
        import os
        token = os.environ.get("CLIPSYNC_BITLY_TOKEN") or os.environ.get("BITLY_TOKEN")
        if not token:
            return PluginResult(
                success=False,
                text=text,
                error="Задайте BITLY_TOKEN или CLIPSYNC_BITLY_TOKEN",
            )
        shortened = []
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                for url in urls[:5]:
                    r = await client.post(
                        "https://api-ssl.bitly.com/v4/shorten",
                        json={"long_url": url},
                        headers={"Authorization": f"Bearer {token}"},
                        timeout=10,
                    )
                    if r.status_code == 200:
                        data = r.json()
                        short = data.get("link", url)
                    else:
                        short = url
                    shortened.append((url, short))
        except Exception as e:
            return PluginResult(success=False, text=text, error=str(e))
        result = text
        for long_u, short_u in shortened:
            result = result.replace(long_u, short_u)
        return PluginResult(success=True, text=result)
