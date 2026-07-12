from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from shared.chaos_middleware import ChaosMiddleware
from shared.correlation import CorrelationMiddleware


def make_app(fault):
    app = FastAPI()
    app.state.http_client = SimpleNamespace(post=AsyncMock())
    fault_state = SimpleNamespace(ACTIVE_FAULT=fault)
    app.add_middleware(
        ChaosMiddleware,
        service="order",
        trace_hop=1,
        fault_state=fault_state,
        telemetry_url="http://telemetry",
    )
    app.add_middleware(CorrelationMiddleware)

    @app.post("/orders")
    async def create_order():
        return {"status": "ok"}

    @app.post("/admin/chaos")
    async def set_chaos():
        return {"status": "cleared"}

    return app


def test_network_drop_emits_fault_and_error_packets():
    app = make_app({
        "enabled": True,
        "fault_type": "network_drop",
        "drop_probability": 1.0,
        "min_delay_ms": 0,
        "max_delay_ms": 0,
    })
    with TestClient(app) as client:
        response = client.post("/orders")

    assert response.status_code == 503
    assert app.state.http_client.post.await_count == 2


def test_admin_endpoint_bypasses_active_fault():
    app = make_app({
        "enabled": True,
        "fault_type": "network_drop",
        "drop_probability": 1.0,
        "min_delay_ms": 0,
        "max_delay_ms": 0,
    })
    with TestClient(app) as client:
        response = client.post("/admin/chaos")

    assert response.status_code == 200


def test_latency_fault_is_exposed_to_route_timing():
    app = make_app({
        "enabled": True,
        "fault_type": "latency_spike",
        "drop_probability": 0,
        "min_delay_ms": 1,
        "max_delay_ms": 1,
    })

    @app.get("/latency")
    async def latency(request: Request):
        return {"injected_latency_ms": request.state.injected_latency_ms}

    with TestClient(app) as client:
        response = client.get("/latency")

    assert response.status_code == 200
    assert response.json()["injected_latency_ms"] == 1
