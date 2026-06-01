import asyncio
import httpx
from . import scenario_store
from .service_registry import SERVICE_URLS

async def chaos_engine_loop(client: httpx.AsyncClient) -> None:
    while True:
        await asyncio.sleep(1)
        for sid, scenario in list(scenario_store.active_scenarios.items()):
            url = SERVICE_URLS.get(scenario.target_service)
            if url is None:
                continue
            try:
                await client.post(
                    f"{url}/admin/chaos",
                    json=scenario.to_fault_config_dict(),
                    timeout=2.0
                )
            except httpx.RequestError:
                pass  # service temporarily unreachable; retry next tick
