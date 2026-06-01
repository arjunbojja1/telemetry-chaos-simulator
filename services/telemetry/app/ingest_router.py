import asyncio
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from shared.log_schema import LogPacket

router = APIRouter()
REJECTED_PACKET_COUNT = 0

@router.post("/ingest", status_code=202)
async def ingest(packet: LogPacket, request: Request):
    global REJECTED_PACKET_COUNT
    queue: asyncio.Queue = request.app.state.queue
    try:
        await asyncio.wait_for(queue.put(packet), timeout=0.1)
        return {"status": "queued"}
    except asyncio.TimeoutError:
        REJECTED_PACKET_COUNT += 1
        return JSONResponse(status_code=503, content={"error": "ingestion_backpressure"})
