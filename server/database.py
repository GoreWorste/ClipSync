"""Подключение к БД сервера (PostgreSQL)."""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from server.config import ServerSettings
from server.logging_config import get_logger
from server.models import Base

logger = get_logger("database")


def get_engine(database_url: str):
    return create_async_engine(
        database_url,
        echo=False,
    )


async def init_db(settings: ServerSettings):
    logger.info("Подключение к БД и создание таблиц")
    engine = get_engine(settings.database_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.debug("Таблицы БД готовы")
    return engine


def get_session_factory(settings: ServerSettings):
    engine = get_engine(settings.database_url)
    return async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_session(settings: ServerSettings) -> AsyncGenerator[AsyncSession, None]:
    factory = get_session_factory(settings)
    async with factory() as session:
        yield session
