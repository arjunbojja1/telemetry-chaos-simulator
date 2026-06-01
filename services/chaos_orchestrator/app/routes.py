import uuid
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from . import scenario_store, load_generator
from .scenario_store import Scenario

router = APIRouter()

class LoadRequest(BaseModel):
    rps: int = 10

@router.post("/scenarios", status_code=201)
async def create_scenario(scenario: Scenario):
    if not scenario.scenario_id:
        scenario.scenario_id = str(uuid.uuid4())
    scenario_store.active_scenarios[scenario.scenario_id] = scenario
    return {"scenario_id": scenario.scenario_id, "status": "created"}

@router.get("/scenarios")
async def list_scenarios():
    return list(scenario_store.active_scenarios.values())

@router.delete("/scenarios/{scenario_id}")
async def delete_scenario(scenario_id: str, request: Request):
    scenario = scenario_store.active_scenarios.pop(scenario_id, None)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Scenario not found")
    import httpx
    from .service_registry import SERVICE_URLS
    url = SERVICE_URLS.get(scenario.target_service)
    if url:
        client: httpx.AsyncClient = request.app.state.http_client
        try:
            await client.post(f"{url}/admin/chaos", json={
                "fault_type": None, "enabled": False,
                "min_delay_ms": 0, "max_delay_ms": 0,
                "drop_probability": 0.0, "corrupt_fields": []
            }, timeout=2.0)
        except Exception:
            pass
    return {"status": "deleted"}

@router.post("/load/start")
async def start_load(body: LoadRequest, request: Request):
    started = load_generator.start_load(body.rps, request.app.state.http_client)
    return {"status": "started" if started else "already_running", "rps": body.rps}

@router.post("/load/stop")
async def stop_load():
    stopped = load_generator.stop_load()
    return {"status": "stopped" if stopped else "not_running"}
