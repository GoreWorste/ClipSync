"""Pytest fixtures."""

import asyncio
import tempfile
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from clipsync.config import Settings
from clipsync.models import Base


@pytest.fixture
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def temp_dir():
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


@pytest.fixture
def settings(temp_dir):
    return Settings(
        data_dir=temp_dir,
        db_path=temp_dir / "test.db",
        max_history=50,
        encryption_enabled=False,
    )


@pytest.fixture
async def db_session(settings):
    url = f"sqlite+aiosqlite:///{settings.db_path}"
    engine = create_async_engine(url, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session
    await engine.dispose()
