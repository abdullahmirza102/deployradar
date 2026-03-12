import asyncio
import json
from contextlib import suppress

from fastapi import WebSocket

from app.core.redis_client import redis_async_client
from app.services.event_bus import EVENT_CHANNEL


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        with suppress(ValueError):
            self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        stale: list[WebSocket] = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception:
                stale.append(connection)
        for connection in stale:
            self.disconnect(connection)


manager = ConnectionManager()


async def redis_event_listener(stop_event: asyncio.Event):
    pubsub = redis_async_client.pubsub(ignore_subscribe_messages=True)
    await pubsub.subscribe(EVENT_CHANNEL)
    try:
        while not stop_event.is_set():
            message = await pubsub.get_message(timeout=1.0)
            if message and message.get("data"):
                data = message["data"]
                if isinstance(data, bytes):
                    data = data.decode("utf-8")
                # Handle legacy python-dict string fallback.
                if data.startswith("{") and "'" in data and '"' not in data:
                    data = data.replace("'", '"')
                try:
                    json.loads(data)
                    wire = data
                except Exception:
                    wire = json.dumps({"event_type": "info", "message": str(data), "payload": {}})
                await manager.broadcast(wire)
            await asyncio.sleep(0.1)
    finally:
        await pubsub.unsubscribe(EVENT_CHANNEL)
        await pubsub.close()
