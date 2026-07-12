import asyncio
import logging
import uuid
import httpx
from .service_registry import SERVICE_URLS

logger = logging.getLogger(__name__)
_running = False
_task: asyncio.Task = None

async def _generate_load(rps: int, client: httpx.AsyncClient) -> None:
    sem = asyncio.Semaphore(min(rps, 50))
    order_url = SERVICE_URLS["order"]
    interval = 1.0 / rps

    async def fire_one():
        async with sem:
            cid = str(uuid.uuid4())
            try:
                await client.post(
                    f"{order_url}/orders",
                    json={"item_id": "load-test", "quantity": 1},
                    headers={"X-Correlation-ID": cid},
                    timeout=15.0
                )
            except httpx.HTTPError as exc:
                logger.warning("Generated request failed: %s", exc)

    while _running:
        asyncio.create_task(fire_one())
        await asyncio.sleep(interval)

def start_load(rps: int, client: httpx.AsyncClient) -> bool:
    global _running, _task
    if _running:
        return False
    _running = True
    _task = asyncio.create_task(_generate_load(rps, client))
    return True

def stop_load() -> bool:
    global _running
    if not _running:
        return False
    _running = False
    return True
