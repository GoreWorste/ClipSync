"""Модели данных для клипов и метаданных."""

from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from sqlalchemy import DateTime, String, Text, Boolean, Integer, Enum as SQLEnum, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class ContentType(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    FILES = "files"


class Base(DeclarativeBase):
    pass


class Clip(Base):
    """Запись в истории буфера обмена."""

    __tablename__ = "clips"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    content_type: Mapped[ContentType] = mapped_column(SQLEnum(ContentType), default=ContentType.TEXT)
    content_raw: Mapped[Optional[bytes]] = mapped_column(Text, nullable=True)  # encrypted or raw
    content_preview: Mapped[str] = mapped_column(String(500), default="")  # plain text preview
    mime_type: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    pinned: Mapped[bool] = mapped_column(Boolean, default=False)
    synced_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    remote_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, unique=True)

    tags: Mapped[list["Tag"]] = relationship(back_populates="clip", cascade="all, delete-orphan")
    category_id: Mapped[Optional[int]] = mapped_column(ForeignKey("categories.id"), nullable=True)
    category: Mapped[Optional["Category"]] = relationship(back_populates="clips")

    def __repr__(self) -> str:
        return f"<Clip id={self.id} type={self.content_type} preview={self.content_preview[:30]!r}...>"


class Tag(Base):
    """Тег для клипа."""

    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64), index=True)
    clip_id: Mapped[int] = mapped_column(ForeignKey("clips.id", ondelete="CASCADE"))

    clip: Mapped["Clip"] = relationship(back_populates="tags")

    def __repr__(self) -> str:
        return f"<Tag {self.name}>"


class Category(Base):
    """Категория для группировки клипов."""

    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), unique=True)
    color: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    order: Mapped[int] = mapped_column(Integer, default=0)

    clips: Mapped[list["Clip"]] = relationship(back_populates="category")

    def __repr__(self) -> str:
        return f"<Category {self.name}>"
