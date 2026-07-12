import os
import uuid
import time
import hashlib
import asyncio
import logging
import httpx
from datetime import datetime, timezone
from fastapi import APIRouter, Request
from pydantic import BaseModel
from shared.log_schema import LogPacket
from . import chaos_state

router = APIRouter()
logger = logging.getLogger(__name__)
TELEMETRY_URL = os.getenv("TELEMETRY_URL", "http://localhost:8005")

class ChargeRequest(BaseModel):
    item_id: str
    quantity: int

async def emit_log(client, packet: LogPacket):
    try:
        await client.post(
            f"{TELEMETRY_URL}/ingest",
            content=packet.model_dump_json(),
            headers={"Content-Type": "application/json"}
        )
    except httpx.HTTPError as exc:
        logger.warning("Failed to emit telemetry: %s", exc)

@router.post("/charge")
async def charge(body: ChargeRequest, request: Request):
    client = request.app.state.http_client
    cid = request.state.correlation_id
    start = time.time() - getattr(request.state, "injected_latency_ms", 0) / 1000

    payload_hash = hashlib.sha256(body.model_dump_json().encode()).hexdigest()

    # Apply schema corruption fault if active (log only — terminal service, no downstream)
    fault = chaos_state.ACTIVE_FAULT
    if fault["enabled"] and fault["fault_type"] == "schema_corruption":
        asyncio.create_task(emit_log(client, LogPacket(
            packet_id=str(uuid.uuid4()), correlation_id=cid,
            service="payment", trace_hop=3,
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            timestamp_epoch=time.time(), level="WARNING",
            event_type="fault_applied", http_method="POST", http_path="/charge",
            fault_type="schema_corruption",
            fault_detail={"corrupt_fields": fault.get("corrupt_fields", [])},
            payload_hash=payload_hash, metadata={}
        )))

    transaction_id = str(uuid.uuid4())
    latency = (time.time() - start) * 1000

    asyncio.create_task(emit_log(client, LogPacket(
        packet_id=str(uuid.uuid4()), correlation_id=cid,
        service="payment", trace_hop=3,
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        timestamp_epoch=time.time(), level="INFO",
        event_type="response_sent", http_method="POST", http_path="/charge",
        http_status=200, latency_ms=latency,
        payload_hash=payload_hash, metadata={}
    )))

    return {"status": "charged", "transaction_id": transaction_id}
