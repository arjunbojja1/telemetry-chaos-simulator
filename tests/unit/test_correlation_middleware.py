import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services"))

def make_app():
    from shared.correlation import CorrelationMiddleware
    app = FastAPI()
    app.add_middleware(CorrelationMiddleware)

    @app.get("/ping")
    async def ping(request: Request):
        return {"cid": request.state.correlation_id}

    return app

def test_generates_correlation_id_when_absent():
    client = TestClient(make_app())
    resp = client.get("/ping")
    assert resp.status_code == 200
    assert "x-correlation-id" in resp.headers
    cid = resp.headers["x-correlation-id"]
    assert len(cid) == 36  # UUID format

def test_preserves_existing_correlation_id():
    client = TestClient(make_app())
    fixed_id = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
    resp = client.get("/ping", headers={"X-Correlation-ID": fixed_id})
    assert resp.headers["x-correlation-id"] == fixed_id

def test_correlation_id_in_request_state():
    client = TestClient(make_app())
    fixed_id = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
    resp = client.get("/ping", headers={"X-Correlation-ID": fixed_id})
    assert resp.json()["cid"] == fixed_id
