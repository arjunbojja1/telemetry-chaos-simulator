import os
import sys
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

ORCHESTRATOR_PATH = os.path.join(
    os.path.dirname(__file__), "../../services/chaos_orchestrator"
)


def make_client():
    for key in list(sys.modules):
        if key == "app" or key.startswith("app."):
            del sys.modules[key]
    if ORCHESTRATOR_PATH in sys.path:
        sys.path.remove(ORCHESTRATOR_PATH)
    sys.path.insert(0, ORCHESTRATOR_PATH)

    from app import scenario_store
    from app.routes import router

    scenario_store.active_scenarios.clear()
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def latency_scenario(scenario_id, target="order"):
    return {
        "scenario_id": scenario_id,
        "target_service": target,
        "fault_type": "latency_spike",
        "min_delay_ms": 1000,
        "max_delay_ms": 1000,
    }


def test_rejects_competing_scenario_for_same_target():
    client = make_client()
    assert client.post("/scenarios", json=latency_scenario("first")).status_code == 201
    response = client.post("/scenarios", json=latency_scenario("second"))
    assert response.status_code == 409


def test_rejects_duplicate_scenario_id():
    client = make_client()
    assert client.post("/scenarios", json=latency_scenario("same")).status_code == 201
    response = client.post("/scenarios", json=latency_scenario("same", "payment"))
    assert response.status_code == 409


def test_rejects_load_above_safety_limit():
    client = make_client()
    response = client.post("/load/start", json={"rps": 101})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_clear_fault_raises_on_rejected_admin_call():
    make_client()
    from app.engine import clear_fault

    response = httpx.Response(
        403,
        request=httpx.Request("POST", "http://order/admin/chaos"),
    )
    client = AsyncMock()
    client.post.return_value = response

    with pytest.raises(httpx.HTTPStatusError):
        await clear_fault(client, "order")
