"""Работа с локальной БД SQLite."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from clipsync.models import Base

from .config import Settings
from .logging_config import get_logger
from .models import Clip, ContentType

logger = get_logger("database")


def get_engine(database_url: str):
    return create_async_engine(
        database_url,
        echo=False,
    )


async def init_db(settings: Settings):
    """Создать таблицы."""
    logger.info("Инициализация БД: %s", settings.database_url.split("///")[-1])
    engine = get_engine(settings.database_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.debug("Таблицы БД созданы/проверены")
    return engine


@asynccontextmanager
async def session_scope(settings: Settings):
    """Контекст сессии БД."""
    engine = get_engine(settings.database_url)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.warning("Откат сессии БД: %s", e)
            raise
        finally:
            await session.close()


async def add_clip(
    session: AsyncSession,
    content_raw: bytes,
    content_type: ContentType = ContentType.TEXT,
    mime_type: str | None = None,
    preview: str = "",
    pinned: bool = False,
) -> Clip:
    """Добавить клип в историю."""
    clip = Clip(
        content_type=content_type,
        content_raw=content_raw,
        content_preview=preview[:500] if preview else "",
        mime_type=mime_type,
        pinned=pinned,
    )
    session.add(clip)
    await session.flush()
    await session.refresh(clip)
    return clip


async def get_clips(
    session: AsyncSession,
    limit: int = 100,
    offset: int = 0,
    content_type: ContentType | None = None,
    pinned_only: bool = False,
    search: str | None = None,
):
    """Получить список клипов с фильтрами."""
    stmt = select(Clip).order_by(Clip.updated_at.desc())
    if content_type:
        stmt = stmt.where(Clip.content_type == content_type)
    if pinned_only:
        stmt = stmt.where(Clip.pinned == True)
    if search:
        stmt = stmt.where(Clip.content_preview.ilike(f"%{search}%"))
    stmt = stmt.offset(offset).limit(limit)
    return (await session.execute(stmt)).scalars().all()


async def get_clip_by_id(session: AsyncSession, clip_id: int) -> Clip | None:
    """Получить клип по id."""
    return (await session.get(Clip, clip_id))


async def delete_clip(session: AsyncSession, clip_id: int) -> bool:
    """Удалить клип."""
    clip = await session.get(Clip, clip_id)
    if clip:
        await session.delete(clip)
        return True
    return False


async def toggle_pinned(session: AsyncSession, clip_id: int) -> bool:
    """Переключить закрепление клипа."""
    clip = await session.get(Clip, clip_id)
    if clip:
        clip.pinned = not clip.pinned
        await session.flush()
        return clip.pinned
    return False
