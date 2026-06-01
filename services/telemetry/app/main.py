import os
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from .ingest_router import router as ingest_router
from .ws_router import router as ws_router
from .queue_worker import run_worker
from . import broadcaster

QUEUE_MAXSIZE = int(os.getenv("QUEUE_MAXSIZE", "1000"))

@asynccontextmanager
async def lifespan(app: FastAPI):
    queue = asyncio.Queue(maxsize=QUEUE_MAXSIZE)
    app.state.queue = queue
    worker_task = asyncio.create_task(run_worker(queue))
    yield
    worker_task.cancel()

app = FastAPI(lifespan=lifespan)
app.include_router(ingest_router)
app.include_router(ws_router)

@app.get("/health")
async def health():
    return {"status": "ok", "service": "telemetry"}

@app.get("/metrics")
async def metrics(request: Request):
    from .ingest_router import REJECTED_PACKET_COUNT
    return {
        "queue_size": request.app.state.queue.qsize(),
        "rejected_packets": REJECTED_PACKET_COUNT,
        "connected_ws_clients": broadcaster.connection_count(),
    }
