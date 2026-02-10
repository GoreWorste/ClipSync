"""Сервисный слой: буфер обмена + БД + шифрование + синхронизация."""

import asyncio
from typing import Optional

from .clipboard import ClipboardMonitor, get_text, set_text
from .logging_config import get_logger
from .config import Settings
from .crypto_utils import ClientCrypto
from .database import (
    add_clip,
    delete_clip,
    get_clip_by_id,
    get_clips,
    init_db,
    session_scope,
    toggle_pinned,
)
from .models import Clip, ContentType

logger = get_logger("service")


class ClipSyncService:
    """Единая точка доступа к истории, буферу и синхронизации."""

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or Settings()
        self._crypto = ClientCrypto() if self.settings.encryption_enabled else None
        self._monitor: Optional[ClipboardMonitor] = None
        self._engine = None

    async def start(self) -> None:
        """Инициализация БД и запуск монитора буфера."""
        logger.info("Запуск сервиса: инициализация БД и монитора буфера")
        self._engine = await init_db(self.settings)
        self._monitor = ClipboardMonitor(
            interval=0.5,
            on_change=self._on_clipboard_change,
        )
        self._monitor.start()
        logger.info("Сервис запущен, история записывается")

    async def stop(self) -> None:
        """Остановить монитор."""
        logger.info("Остановка сервиса")
        if self._monitor:
            self._monitor.stop()
        if self._engine:
            await self._engine.dispose()
        logger.debug("Сервис остановлен")

    async def _on_clipboard_change(self, text: str, image_raw: Optional[bytes], mime: Optional[str]) -> None:
        """Обработчик изменения буфера: сохранить в БД."""
        if not text and not image_raw:
            return
        logger.debug("Новое копирование: %s", "image" if image_raw else "text, len=%s" % (len(text) if text else 0))
        async with session_scope(self.settings) as session:
            if image_raw:
                content = image_raw
                ctype = ContentType.IMAGE
                preview = "[Image]"
                mime_type = mime or "image/png"
            else:
                content = text.encode("utf-8")
                ctype = ContentType.TEXT
                preview = text[:500]
                mime_type = "text/plain"
            if self._crypto and self._crypto.enabled:
                content = self._crypto.encrypt(content)
            clip = await add_clip(
                session,
                content_raw=content,
                content_type=ctype,
                mime_type=mime_type,
                preview=preview,
            )
            logger.debug("Клип сохранён id=%s type=%s", clip.id, ctype)

    async def get_history(
        self,
        limit: int = 100,
        offset: int = 0,
        content_type: Optional[ContentType] = None,
        pinned_only: bool = False,
        search: Optional[str] = None,
    ) -> list[Clip]:
        """Список клипов с фильтрами."""
        async with session_scope(self.settings) as session:
            return await get_clips(
                session,
                limit=min(limit, self.settings.max_history),
                offset=offset,
                content_type=content_type,
                pinned_only=pinned_only,
                search=search,
            )

    async def get_clip_content(self, clip_id: int) -> Optional[bytes]:
        """Получить расшифрованное содержимое клипа."""
        async with session_scope(self.settings) as session:
            clip = await get_clip_by_id(session, clip_id)
            if not clip or not clip.content_raw:
                return None
            raw = clip.content_raw
            if isinstance(raw, str):
                raw = raw.encode("utf-8")
            if self._crypto and self._crypto.enabled:
                raw = self._crypto.decrypt(raw)
            return raw

    async def copy_to_clipboard(self, clip_id: int) -> bool:
        """Скопировать клип в буфер обмена."""
        content = await self.get_clip_content(clip_id)
        if content is None:
            logger.warning("Клип не найден или пустой: id=%s", clip_id)
            return False
        set_text(content.decode("utf-8", errors="replace"))
        logger.debug("Клип id=%s скопирован в буфер", clip_id)
        return True

    async def delete_clip(self, clip_id: int) -> bool:
        async with session_scope(self.settings) as session:
            return await delete_clip(session, clip_id)

    async def pin_toggle(self, clip_id: int) -> bool:
        async with session_scope(self.settings) as session:
            return await toggle_pinned(session, clip_id)
