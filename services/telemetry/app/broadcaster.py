import asyncio
from typing import Set
from fastapi import WebSocket, WebSocketDisconnect

_connections: Set[WebSocket] = set()

def add(ws: WebSocket) -> None:
    _connections.add(ws)

def remove(ws: WebSocket) -> None:
    _connections.discard(ws)

async def broadcast(message: str) -> None:
    dead = set()
    for ws in list(_connections):
        try:
            await asyncio.wait_for(ws.send_text(message), timeout=1.0)
        except (asyncio.TimeoutError, RuntimeError, WebSocketDisconnect):
            dead.add(ws)
    for ws in dead:
        _connections.discard(ws)

def connection_count() -> int:
    return len(_connections)
