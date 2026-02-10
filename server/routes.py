"""REST API и WebSocket для синхронизации клипов."""

import base64

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.auth import hash_password, verify_password, create_access_token
from server.deps import get_db, get_current_user, get_settings
from server.logging_config import get_logger
from server.models import User, SyncClip, ContentType
from server.schemas import UserCreate, UserResponse, Token, ClipResponse, ClipPayload
from server.config import ServerSettings

router = APIRouter()
logger = get_logger("routes")


@router.post("/register", response_model=UserResponse)
async def register(
    data: UserCreate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.email == data.email))
    if result.scalar_one_or_none():
        logger.warning("Регистрация: email уже занят %s", data.email)
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    logger.info("Зарегистрирован пользователь: %s", user.email)
    return user


@router.post("/token", response_model=Token)
async def login(
    data: UserCreate,
    db: AsyncSession = Depends(get_db),
    settings: ServerSettings = Depends(get_settings),
):
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()
    if not user or not verify_password(data.password, user.hashed_password):
        logger.warning("Неудачный вход: %s", data.email)
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="User disabled")
    token = create_access_token(settings, user.id)
    logger.info("Вход пользователя: %s", user.email)
    return Token(access_token=token)


@router.get("/clips", response_model=list[ClipResponse])
async def list_clips(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    limit: int = 100,
    offset: int = 0,
):
    result = await db.execute(
        select(SyncClip)
        .where(SyncClip.user_id == current_user.id)
        .order_by(SyncClip.updated_at.desc())
        .offset(offset)
        .limit(limit)
    )
    return result.scalars().all()


@router.post("/clips", response_model=ClipResponse)
async def create_clip(
    payload: ClipPayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        ctype = ContentType(payload.content_type)
    except ValueError:
        ctype = ContentType.TEXT
    content_bytes = base64.b64decode(payload.content_encrypted)
    clip = SyncClip(
        user_id=current_user.id,
        content_type=ctype,
        content_encrypted=content_bytes,
        content_preview=payload.content_preview,
        mime_type=payload.mime_type,
        pinned=payload.pinned,
        meta=payload.meta,
    )
    if payload.id:
        clip.id = payload.id
    db.add(clip)
    await db.commit()
    await db.refresh(clip)
    logger.info("Создан клип id=%s user=%s type=%s", clip.id, current_user.id, clip.content_type)
    return clip


@router.get("/clips/{clip_id}", response_model=ClipResponse)
async def get_clip(
    clip_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(SyncClip).where(SyncClip.id == clip_id, SyncClip.user_id == current_user.id)
    )
    clip = result.scalar_one_or_none()
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
    return clip


@router.delete("/clips/{clip_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_clip(
    clip_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(SyncClip).where(SyncClip.id == clip_id, SyncClip.user_id == current_user.id)
    )
    clip = result.scalar_one_or_none()
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
    await db.delete(clip)
    await db.commit()
    logger.info("Удалён клип id=%s user=%s", clip_id, current_user.id)


# WebSocket для мгновенных уведомлений о новых клипах
from fastapi import WebSocket, WebSocketDisconnect

ws_router = APIRouter()
active_connections: dict[str, list[WebSocket]] = {}  # user_id -> [ws]


@ws_router.websocket("/ws")
async def websocket_sync(websocket: WebSocket):
    """Подключение по WebSocket; клиент отправляет token, затем получает push о новых клипах."""
    await websocket.accept()
    try:
        token = await websocket.receive_text()
        settings = ServerSettings()
        from server.auth import decode_token
        sub = decode_token(settings, token)
        if not sub:
            logger.warning("WebSocket: неверный токен")
            await websocket.close(code=4001)
            return
        user_id = sub
        if user_id not in active_connections:
            active_connections[user_id] = []
        active_connections[user_id].append(websocket)
        logger.info("WebSocket подключён: user=%s", user_id)
        try:
            while True:
                msg = await websocket.receive_text()
                # Echo or handle commands (e.g. "ping")
                if msg == "ping":
                    await websocket.send_text("pong")
        except WebSocketDisconnect:
            logger.debug("WebSocket отключён: user=%s", user_id)
        finally:
            active_connections[user_id].remove(websocket)
            if not active_connections[user_id]:
                del active_connections[user_id]
    except Exception as e:
        logger.warning("WebSocket ошибка: %s", e)
        await websocket.close()


def notify_clip_created(user_id: str, clip_id: str):
    """Отправить уведомление всем подключённым клиентам пользователя."""
    for ws in active_connections.get(user_id, []):
        try:
            import asyncio
            asyncio.create_task(ws.send_text(f'{{"event":"clip","id":"{clip_id}"}}'))
        except Exception:
            pass
