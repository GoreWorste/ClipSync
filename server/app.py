"""FastAPI приложение сервера синхронизации ClipSync."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from server.config import ServerSettings
from server.database import init_db
from server.logging_config import setup_logging, get_logger, log_requests
from server.routes import router, ws_router

logger = get_logger("app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = ServerSettings()
    setup_logging(level=settings.log_level)
    logger.info("Запуск сервера ClipSync, уровень логов: %s", settings.log_level)
    await init_db(settings)
    logger.info("БД инициализирована")
    yield
    logger.info("Остановка сервера")


app = FastAPI(
    title="ClipSync Sync API",
    description="Сервер синхронизации буфера обмена между устройствами",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.middleware("http")(log_requests)

app.include_router(router, prefix="/api", tags=["api"])
app.include_router(ws_router, tags=["websocket"])


@app.get("/")
async def root():
    """Корневая страница — подсказка для доступа с браузера/телефона."""
    return {
        "service": "ClipSync Sync API",
        "docs": "/docs",
        "health": "/health",
        "hint": "Откройте /docs для Swagger или /health для проверки.",
    }


@app.get("/health")
async def health():
    logger.debug("Health check")
    return {"status": "ok"}
