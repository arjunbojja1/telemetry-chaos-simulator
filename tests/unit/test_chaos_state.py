import sys, os
_ORDER_PATH = os.path.join(os.path.dirname(__file__), "../../services/order")

def _use_order_app():
    for _k in list(sys.modules.keys()):
        if _k == "app" or _k.startswith("app."):
            del sys.modules[_k]
    if _ORDER_PATH not in sys.path:
        sys.path.insert(0, _ORDER_PATH)
    else:
        sys.path.remove(_ORDER_PATH)
        sys.path.insert(0, _ORDER_PATH)

import pytest
from fastapi.testclient import TestClient
CHAOS_HEADERS = {"X-Chaos-Token": "local-dev-token"}

def get_app():
    _use_order_app()
    import importlib
    import app.chaos_state as cs
    importlib.reload(cs)
    from fastapi import FastAPI
    from app.chaos_router import router
    fapp = FastAPI()
    fapp.include_router(router)
    return fapp

def test_default_state_is_disabled():
    _use_order_app()
    import importlib
    import app.chaos_state as cs
    importlib.reload(cs)
    assert cs.ACTIVE_FAULT["enabled"] is False
    assert cs.ACTIVE_FAULT["fault_type"] is None

def test_post_chaos_sets_latency_spike():
    client = TestClient(get_app())
    resp = client.post("/admin/chaos", headers=CHAOS_HEADERS, json={
        "fault_type": "latency_spike",
        "enabled": True,
        "min_delay_ms": 1000,
        "max_delay_ms": 3000,
        "drop_probability": 0.0,
        "corrupt_fields": []
    })
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"

def test_get_chaos_returns_current_state():
    client = TestClient(get_app())
    client.post("/admin/chaos", headers=CHAOS_HEADERS, json={
        "fault_type": "network_drop",
        "enabled": True,
        "min_delay_ms": 0,
        "max_delay_ms": 0,
        "drop_probability": 1.0,
        "corrupt_fields": []
    })
    resp = client.get("/admin/chaos", headers=CHAOS_HEADERS)
    assert resp.json()["fault_type"] == "network_drop"
    assert resp.json()["enabled"] is True

def test_disable_clears_fault():
    client = TestClient(get_app())
    client.post("/admin/chaos", headers=CHAOS_HEADERS, json={
        "fault_type": "latency_spike", "enabled": True,
        "min_delay_ms": 500, "max_delay_ms": 500,
        "drop_probability": 0.0, "corrupt_fields": []
    })
    client.post("/admin/chaos", headers=CHAOS_HEADERS, json={
        "fault_type": None, "enabled": False,
        "min_delay_ms": 0, "max_delay_ms": 0,
        "drop_probability": 0.0, "corrupt_fields": []
    })
    resp = client.get("/admin/chaos", headers=CHAOS_HEADERS)
    assert resp.json()["enabled"] is False

def test_admin_endpoint_rejects_missing_token():
    client = TestClient(get_app())
    resp = client.get("/admin/chaos")
    assert resp.status_code == 403
