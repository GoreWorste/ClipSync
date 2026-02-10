"""Тесты моделей и БД."""

import pytest
from clipsync.database import add_clip, get_clips, get_clip_by_id, delete_clip, toggle_pinned
from clipsync.models import ContentType


@pytest.mark.asyncio
async def test_add_and_get_clips(db_session):
    clip = await add_clip(
        db_session,
        content_raw=b"hello",
        content_type=ContentType.TEXT,
        preview="hello",
    )
    await db_session.commit()
    assert clip.id is not None
    assert clip.content_preview == "hello"

    clips = await get_clips(db_session, limit=10)
    assert len(clips) >= 1
    assert clips[0].content_preview == "hello"


@pytest.mark.asyncio
async def test_get_clip_by_id(db_session):
    clip = await add_clip(db_session, content_raw=b"test", preview="test")
    await db_session.commit()
    found = await get_clip_by_id(db_session, clip.id)
    assert found is not None
    assert found.id == clip.id


@pytest.mark.asyncio
async def test_delete_clip(db_session):
    clip = await add_clip(db_session, content_raw=b"to delete", preview="to delete")
    await db_session.commit()
    ok = await delete_clip(db_session, clip.id)
    await db_session.commit()
    assert ok is True
    found = await get_clip_by_id(db_session, clip.id)
    assert found is None


@pytest.mark.asyncio
async def test_toggle_pinned(db_session):
    clip = await add_clip(db_session, content_raw=b"pin me", preview="pin me")
    await db_session.commit()
    assert clip.pinned is False
    pinned = await toggle_pinned(db_session, clip.id)
    await db_session.commit()
    assert pinned is True
    pinned2 = await toggle_pinned(db_session, clip.id)
    await db_session.commit()
    assert pinned2 is False
