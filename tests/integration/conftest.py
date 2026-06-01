import pytest
import httpx

BASE_URLS = {
    "order": "http://localhost:8001",
    "inventory": "http://localhost:8002",
    "payment": "http://localhost:8003",
    "chaos": "http://localhost:8004",
    "telemetry": "http://localhost:8005",
}

@pytest.fixture
def urls():
    return BASE_URLS

@pytest.fixture
async def async_client():
    async with httpx.AsyncClient(timeout=15.0) as client:
        yield client
