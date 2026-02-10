"""Плагин: перевод текста (DeepL / Yandex API)."""

from typing import Optional

from clipsync.plugins.base import ClipPlugin, PluginResult
from clipsync.plugins import register_plugin


@register_plugin
class TranslatePlugin(ClipPlugin):
    """
    Перевод текста. Поддерживается DeepL (DEEPL_AUTH_KEY) или Yandex (YANDEX_TRANSLATE_KEY).
    kwargs: target_lang (например "en"), source_lang (опционально).
    """
    name = "translate"
    description = "Перевод текста (DeepL / Yandex)"

    async def process(
        self,
        text: str,
        mime_type: Optional[str] = None,
        target_lang: str = "en",
        source_lang: Optional[str] = None,
        **kwargs,
    ) -> PluginResult:
        if not text or not text.strip():
            return PluginResult(success=False, text=text, error="Пустой ввод")
        import os
        deepl_key = os.environ.get("DEEPL_AUTH_KEY") or os.environ.get("CLIPSYNC_DEEPL_KEY")
        yandex_key = os.environ.get("YANDEX_TRANSLATE_KEY") or os.environ.get("CLIPSYNC_YANDEX_KEY")
        if deepl_key:
            return await self._deepl(text, deepl_key, target_lang, source_lang)
        if yandex_key:
            return await self._yandex(text, yandex_key, target_lang, source_lang)
        return PluginResult(
            success=False,
            text=text,
            error="Задайте DEEPL_AUTH_KEY или YANDEX_TRANSLATE_KEY",
        )

    async def _deepl(
        self,
        text: str,
        key: str,
        target_lang: str,
        source_lang: Optional[str],
    ) -> PluginResult:
        try:
            import httpx
            params = {"auth_key": key, "text": text, "target_lang": target_lang.upper()[:2]}
            if source_lang:
                params["source_lang"] = source_lang.upper()[:2]
            async with httpx.AsyncClient() as client:
                r = await client.post(
                    "https://api-free.deepl.com/v2/translate",
                    data=params,
                    timeout=15,
                )
                if r.status_code != 200:
                    return PluginResult(success=False, text=text, error=r.text)
                data = r.json()
                translated = data.get("translations", [{}])[0].get("text", text)
                return PluginResult(success=True, text=translated)
        except Exception as e:
            return PluginResult(success=False, text=text, error=str(e))

    async def _yandex(
        self,
        text: str,
        key: str,
        target_lang: str,
        source_lang: Optional[str],
    ) -> PluginResult:
        try:
            import httpx
            params = {"key": key, "text": text, "lang": target_lang}
            if source_lang:
                params["lang"] = f"{source_lang}-{target_lang}"
            async with httpx.AsyncClient() as client:
                r = await client.get(
                    "https://translate.yandex.net/api/v1.5/tr.json/translate",
                    params=params,
                    timeout=15,
                )
                if r.status_code != 200:
                    return PluginResult(success=False, text=text, error=r.text)
                data = r.json()
                translated = "".join(data.get("text", [text]))
                return PluginResult(success=True, text=translated)
        except Exception as e:
            return PluginResult(success=False, text=text, error=str(e))
