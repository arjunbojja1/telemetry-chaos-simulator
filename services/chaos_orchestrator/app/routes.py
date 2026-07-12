import uuid
import httpx
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from . import scenario_store, load_generator
from .engine import clear_fault
from .scenario_store import Scenario

router = APIRouter()

class LoadRequest(BaseModel):
    rps: int = Field(default=10, ge=1, le=100)

@router.post("/scenarios", status_code=201)
async def create_scenario(scenario: Scenario):
    expired_ids = [
        scenario_id
        for scenario_id, existing in scenario_store.active_scenarios.items()
        if existing.is_expired()
    ]
    for scenario_id in expired_ids:
        scenario_store.active_scenarios.pop(scenario_id, None)

    if scenario.scenario_id and scenario.scenario_id in scenario_store.active_scenarios:
        raise HTTPException(status_code=409, detail="Scenario ID already exists")

    for existing in scenario_store.active_scenarios.values():
        if existing.target_service == scenario.target_service and not existing.is_expired():
            raise HTTPException(
                status_code=409,
                detail=f"{scenario.target_service} already has an active scenario",
            )
    if not scenario.scenario_id:
        scenario.scenario_id = str(uuid.uuid4())
    scenario_store.active_scenarios[scenario.scenario_id] = scenario
    return scenario

@router.get("/scenarios")
async def list_scenarios():
    return list(scenario_store.active_scenarios.values())

@router.delete("/scenarios/{scenario_id}")
async def delete_scenario(scenario_id: str, request: Request):
    scenario = scenario_store.active_scenarios.get(scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Scenario not found")
    client = request.app.state.http_client
    try:
        await clear_fault(client, scenario.target_service)
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Target fault could not be cleared: {exc}",
        ) from exc
    scenario_store.active_scenarios.pop(scenario_id, None)
    return {"status": "deleted"}

@router.post("/load/start")
async def start_load(body: LoadRequest, request: Request):
    started = load_generator.start_load(body.rps, request.app.state.http_client)
    return {"status": "started" if started else "already_running", "rps": body.rps}

@router.post("/load/stop")
async def stop_load():
    stopped = load_generator.stop_load()
    return {"status": "stopped" if stopped else "not_running"}
