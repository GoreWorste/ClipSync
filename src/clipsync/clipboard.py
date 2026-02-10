"""Мониторинг буфера обмена (кроссплатформенный)."""

import asyncio
from typing import Callable, Awaitable

import pyperclip

from .logging_config import get_logger

logger = get_logger("clipboard")

# На Windows/Linux с X — текст; изображения требуют платформенных биндингов (tk, qt, gtk)
try:
    from PIL import ImageGrab
    HAS_IMAGE_GRAB = True
except Exception:
    HAS_IMAGE_GRAB = False


ClipboardCallback = Callable[[str, bytes | None, str | None], Awaitable[None]]


def get_text() -> str:
    """Текущий текст в буфере."""
    try:
        return pyperclip.paste() or ""
    except Exception as e:
        logger.debug("Ошибка чтения буфера: %s", e)
        return ""


def get_image_raw() -> bytes | None:
    """Получить изображение из буфера (если есть). Платформенно-зависимо."""
    if not HAS_IMAGE_GRAB:
        return None
    try:
        im = ImageGrab.grabclipboard()
        if im is None:
            return None
        # PNG bytes
        import io
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        return None


def set_text(text: str) -> None:
    """Установить текст в буфер."""
    pyperclip.copy(text)


class ClipboardMonitor:
    """Опрос буфера обмена и вызов callback при изменении."""

    def __init__(self, interval: float = 0.5, on_change: ClipboardCallback | None = None):
        self.interval = interval
        self.on_change = on_change
        self._last_text = ""
        self._last_image: bytes | None = None
        self._running = False
        self._task: asyncio.Task | None = None

    async def _poll(self) -> None:
        while self._running:
            text = get_text()
            image = get_image_raw()
            if text != self._last_text:
                self._last_text = text
                if text and self.on_change:
                    await self.on_change(text, None, "text/plain")
            elif image is not None and image != self._last_image:
                self._last_image = image
                if self.on_change:
                    await self.on_change("", image, "image/png")
            await asyncio.sleep(self.interval)

    def start(self) -> None:
        self._running = True
        self._last_text = get_text()
        self._last_image = get_image_raw()
        self._task = asyncio.create_task(self._poll())
        logger.debug("Монитор буфера запущен, интервал %.1f с", self.interval)

    def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            self._task = None
        logger.debug("Монитор буфера остановлен")
