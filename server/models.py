"""Модели сервера: пользователи и клипы для синхронизации."""

from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from sqlalchemy import DateTime, String, Text, Boolean, Integer, Enum as SQLEnum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class ContentType(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    FILES = "files"


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid4] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    clips: Mapped[list["SyncClip"]] = relationship(back_populates="user", cascade="all, delete-orphan")


def _new_id() -> str:
    return uuid4().hex


class SyncClip(Base):
    """Клип на сервере (зашифрованный контент от клиента)."""

    __tablename__ = "sync_clips"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_new_id)
    user_id: Mapped[uuid4] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"))
    content_type: Mapped[ContentType] = mapped_column(SQLEnum(ContentType), default=ContentType.TEXT)
    content_encrypted: Mapped[bytes] = mapped_column(Text)  # encrypted payload from client
    content_preview: Mapped[str] = mapped_column(String(500), default="")
    mime_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    pinned: Mapped[bool] = mapped_column(Boolean, default=False)
    meta: Mapped[dict | None] = mapped_column(JSONB, nullable=True)  # tags, category

    user: Mapped["User"] = relationship(back_populates="clips")
