import pytest
import httpx
import uuid

@pytest.mark.asyncio
async def test_order_returns_200():
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post("http://localhost:8001/orders",
                                 json={"item_id": "test-item", "quantity": 1})
    assert resp.status_code == 200

@pytest.mark.asyncio
async def test_correlation_id_propagated():
    cid = str(uuid.uuid4())
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post("http://localhost:8001/orders",
                                 json={"item_id": "test-item", "quantity": 1},
                                 headers={"X-Correlation-ID": cid})
    assert resp.headers.get("x-correlation-id") == cid

@pytest.mark.asyncio
async def test_order_generates_correlation_id_if_absent():
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post("http://localhost:8001/orders",
                                 json={"item_id": "test-item", "quantity": 1})
    cid = resp.headers.get("x-correlation-id")
    assert cid is not None
    assert len(cid) == 36
