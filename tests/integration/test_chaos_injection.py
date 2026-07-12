import pytest
import httpx
import uuid
import time

@pytest.mark.asyncio
async def test_latency_spike_slows_response():
    async with httpx.AsyncClient(timeout=15.0) as client:
        scenario_id = str(uuid.uuid4())
        await client.post("http://localhost:8004/scenarios", json={
            "scenario_id": scenario_id,
            "target_service": "order",
            "fault_type": "latency_spike",
            "enabled": True,
            "min_delay_ms": 1000,
            "max_delay_ms": 1000,
        })
        await __import__("asyncio").sleep(1.5)  # wait for engine push

        start = time.time()
        resp = await client.post("http://localhost:8001/orders",
                                 json={"item_id": "latency-test", "quantity": 1})
        elapsed = time.time() - start
        assert elapsed >= 1.0

        await client.delete(f"http://localhost:8004/scenarios/{scenario_id}")

@pytest.mark.asyncio
async def test_network_drop_returns_503():
    async with httpx.AsyncClient(timeout=15.0) as client:
        scenario_id = str(uuid.uuid4())
        await client.post("http://localhost:8004/scenarios", json={
            "scenario_id": scenario_id,
            "target_service": "order",
            "fault_type": "network_drop",
            "enabled": True,
            "drop_probability": 1.0,
        })
        await __import__("asyncio").sleep(1.5)

        resp = await client.post("http://localhost:8001/orders",
                                 json={"item_id": "drop-test", "quantity": 1})
        assert resp.status_code == 503

        await client.delete(f"http://localhost:8004/scenarios/{scenario_id}")

@pytest.mark.asyncio
async def test_downstream_network_drop_status_propagates_to_order():
    async with httpx.AsyncClient(timeout=15.0) as client:
        scenario_id = str(uuid.uuid4())
        created = await client.post("http://localhost:8004/scenarios", json={
            "scenario_id": scenario_id,
            "target_service": "payment",
            "fault_type": "network_drop",
            "enabled": True,
            "drop_probability": 1.0,
        })
        assert created.status_code == 201
        await __import__("asyncio").sleep(1.5)

        resp = await client.post(
            "http://localhost:8001/orders",
            json={"item_id": "downstream-drop-test", "quantity": 1},
        )
        assert resp.status_code == 503

        await client.delete(f"http://localhost:8004/scenarios/{scenario_id}")
