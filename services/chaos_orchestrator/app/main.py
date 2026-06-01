import asyncio
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI
from .routes import router
from .engine import chaos_engine_loop

@asynccontextmanager
async def lifespan(app: FastAPI):
    client = httpx.AsyncClient()
    app.state.http_client = client
    engine_task = asyncio.create_task(chaos_engine_loop(client))
    yield
    engine_task.cancel()
    await client.aclose()

app = FastAPI(lifespan=lifespan)
app.include_router(router)

@app.get("/health")
async def health():
    return {"status": "ok", "service": "chaos-orchestrator"}
