import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/order"))
import pytest
from fastapi.testclient import TestClient

def get_app():
    import importlib
    import app.chaos_state as cs
    importlib.reload(cs)
    from fastapi import FastAPI
    from app.chaos_router import router
    app = FastAPI()
    app.include_router(router)
    return app

def test_default_state_is_disabled():
    import importlib
    import app.chaos_state as cs
    importlib.reload(cs)
    assert cs.ACTIVE_FAULT["enabled"] is False
    assert cs.ACTIVE_FAULT["fault_type"] is None

def test_post_chaos_sets_latency_spike():
    client = TestClient(get_app())
    resp = client.post("/admin/chaos", json={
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
    client.post("/admin/chaos", json={
        "fault_type": "network_drop",
        "enabled": True,
        "min_delay_ms": 0,
        "max_delay_ms": 0,
        "drop_probability": 1.0,
        "corrupt_fields": []
    })
    resp = client.get("/admin/chaos")
    assert resp.json()["fault_type"] == "network_drop"
    assert resp.json()["enabled"] is True

def test_disable_clears_fault():
    client = TestClient(get_app())
    client.post("/admin/chaos", json={
        "fault_type": "latency_spike", "enabled": True,
        "min_delay_ms": 500, "max_delay_ms": 500,
        "drop_probability": 0.0, "corrupt_fields": []
    })
    client.post("/admin/chaos", json={
        "fault_type": None, "enabled": False,
        "min_delay_ms": 0, "max_delay_ms": 0,
        "drop_probability": 0.0, "corrupt_fields": []
    })
    resp = client.get("/admin/chaos")
    assert resp.json()["enabled"] is False
