import asyncio
import logging
import os
import httpx
from . import scenario_store
from .service_registry import SERVICE_URLS

logger = logging.getLogger(__name__)
CHAOS_HEADERS = {
    "X-Chaos-Token": os.getenv("CHAOS_ADMIN_TOKEN", "local-dev-token")
}

DISABLED_FAULT = {
    "fault_type": None,
    "enabled": False,
    "min_delay_ms": 0,
    "max_delay_ms": 0,
    "drop_probability": 0.0,
    "corrupt_fields": [],
}


async def clear_fault(client: httpx.AsyncClient, target_service: str) -> None:
    url = SERVICE_URLS[target_service]
    response = await client.post(
        f"{url}/admin/chaos",
        json=DISABLED_FAULT,
        headers=CHAOS_HEADERS,
        timeout=2.0,
    )
    response.raise_for_status()


async def chaos_engine_loop(client: httpx.AsyncClient) -> None:
    while True:
        await asyncio.sleep(1)
        for sid, scenario in list(scenario_store.active_scenarios.items()):
            if scenario.is_expired():
                try:
                    await clear_fault(client, scenario.target_service)
                    scenario_store.active_scenarios.pop(sid, None)
                except httpx.HTTPError as exc:
                    logger.warning("Failed to clear expired scenario %s: %s", sid, exc)
                continue

            url = SERVICE_URLS.get(scenario.target_service)
            if url is None:
                continue
            try:
                response = await client.post(
                    f"{url}/admin/chaos",
                    json=scenario.to_fault_config_dict(),
                    headers=CHAOS_HEADERS,
                    timeout=2.0
                )
                response.raise_for_status()
            except httpx.HTTPError as exc:
                logger.warning("Failed to push scenario %s: %s", sid, exc)
