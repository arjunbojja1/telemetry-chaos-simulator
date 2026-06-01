import asyncio
from typing import Set
from fastapi import WebSocket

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
        except Exception:
            dead.add(ws)
    for ws in dead:
        _connections.discard(ws)

def connection_count() -> int:
    return len(_connections)
