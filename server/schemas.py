"""Pydantic-схемы API."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr


class UserCreate(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    is_active: bool
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ClipCreate(BaseModel):
    content_type: str = "text"
    content_encrypted: str  # base64
    content_preview: str = ""
    mime_type: str | None = None
    pinned: bool = False
    meta: dict | None = None


class ClipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    content_type: str
    content_preview: str
    mime_type: str | None
    created_at: datetime
    updated_at: datetime
    pinned: bool
    meta: dict | None


class ClipPayload(BaseModel):
    """Тело клипа для синхронизации (контент зашифрован на клиенте)."""
    id: str | None = None
    content_type: str
    content_encrypted: str  # base64
    content_preview: str = ""
    mime_type: str | None = None
    pinned: bool = False
    meta: dict | None = None
