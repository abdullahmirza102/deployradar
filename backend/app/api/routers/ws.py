from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.websocket_manager import manager

router = APIRouter()


@router.websocket("/live-feed")
async def live_feed(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Keepalive and graceful reconnect support on the client side.
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:
        manager.disconnect(websocket)
