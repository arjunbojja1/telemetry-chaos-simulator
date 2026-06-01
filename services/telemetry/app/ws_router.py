from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from . import broadcaster

router = APIRouter()

@router.websocket("/ws")
async def ws_endpoint(websocket: WebSocket):
    await websocket.accept()
    broadcaster.add(websocket)
    try:
        while True:
            await websocket.receive_text()  # keep-alive; client can send pings
    except WebSocketDisconnect:
        pass
    finally:
        broadcaster.remove(websocket)
