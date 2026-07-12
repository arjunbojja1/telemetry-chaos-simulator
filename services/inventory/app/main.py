import os
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI
from .chaos_router import router as chaos_router
from .routes import router as inventory_router
from . import chaos_state
from shared.chaos_middleware import ChaosMiddleware
from shared.correlation import CorrelationMiddleware

_http_client: httpx.AsyncClient = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global _http_client
    _http_client = httpx.AsyncClient(timeout=10.0)
    app.state.http_client = _http_client
    yield
    await _http_client.aclose()

app = FastAPI(lifespan=lifespan)
app.add_middleware(
    ChaosMiddleware,
    service="inventory",
    trace_hop=2,
    fault_state=chaos_state,
    telemetry_url=os.getenv("TELEMETRY_URL", "http://localhost:8005"),
)
app.add_middleware(CorrelationMiddleware)
app.include_router(chaos_router)
app.include_router(inventory_router)

@app.get("/health")
async def health():
    return {"status": "ok", "service": "inventory"}
