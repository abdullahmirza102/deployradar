import asyncio
import contextlib

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.services.websocket_manager import redis_event_listener

settings = get_settings()
app = FastAPI(title=settings.app_name, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()] or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.api_prefix)

stop_event: asyncio.Event | None = None
redis_listener_task: asyncio.Task | None = None


@app.get("/health")
def healthcheck():
    return {"status": "ok"}


@app.on_event("startup")
async def on_startup():
    global stop_event, redis_listener_task
    if settings.enable_redis_listener:
        stop_event = asyncio.Event()
        redis_listener_task = asyncio.create_task(redis_event_listener(stop_event))


@app.on_event("shutdown")
async def on_shutdown():
    global redis_listener_task
    if stop_event:
        stop_event.set()
    if redis_listener_task:
        redis_listener_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await redis_listener_task
