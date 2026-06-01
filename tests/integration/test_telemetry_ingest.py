import pytest
import httpx
import uuid
import time

def make_packet(cid=None):
    return {
        "packet_id": str(uuid.uuid4()),
        "correlation_id": cid or str(uuid.uuid4()),
        "service": "order",
        "trace_hop": 1,
        "timestamp_utc": "2026-05-31T12:00:00Z",
        "timestamp_epoch": time.time(),
        "level": "INFO",
        "event_type": "response_sent",
        "http_method": "POST",
        "http_path": "/orders",
        "metadata": {}
    }

@pytest.mark.asyncio
async def test_valid_packet_returns_202():
    async with httpx.AsyncClient() as client:
        resp = await client.post("http://localhost:8005/ingest", json=make_packet())
    assert resp.status_code == 202

@pytest.mark.asyncio
async def test_malformed_packet_returns_422():
    bad_packet = {"packet_id": "abc"}  # missing required fields
    async with httpx.AsyncClient() as client:
        resp = await client.post("http://localhost:8005/ingest", json=bad_packet)
    assert resp.status_code == 422
