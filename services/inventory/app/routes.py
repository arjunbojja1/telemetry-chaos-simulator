import os
import uuid
import time
import hashlib
import asyncio
import logging
import httpx
from fastapi.responses import JSONResponse
from datetime import datetime, timezone
from fastapi import APIRouter, Request
from pydantic import BaseModel
from shared.log_schema import LogPacket
from . import chaos_state

router = APIRouter()
logger = logging.getLogger(__name__)
TELEMETRY_URL = os.getenv("TELEMETRY_URL", "http://localhost:8005")
PAYMENT_URL = os.getenv("PAYMENT_URL", "http://localhost:8003")

class ReserveRequest(BaseModel):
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

@router.post("/reserve")
async def reserve_item(body: ReserveRequest, request: Request):
    client = request.app.state.http_client
    cid = request.state.correlation_id
    start = time.time() - getattr(request.state, "injected_latency_ms", 0) / 1000

    payload_hash = hashlib.sha256(body.model_dump_json().encode()).hexdigest()

    # Apply schema corruption fault if active
    downstream_body = body.model_dump()
    fault = chaos_state.ACTIVE_FAULT
    if fault["enabled"] and fault["fault_type"] == "schema_corruption":
        for field in fault["corrupt_fields"]:
            if field in downstream_body:
                downstream_body[field] = None
        asyncio.create_task(emit_log(client, LogPacket(
            packet_id=str(uuid.uuid4()), correlation_id=cid,
            service="inventory", trace_hop=2,
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            timestamp_epoch=time.time(), level="WARNING",
            event_type="fault_applied", http_method="POST", http_path="/reserve",
            fault_type="schema_corruption",
            fault_detail={"corrupt_fields": fault["corrupt_fields"]},
            payload_hash=payload_hash, metadata={}
        )))

    asyncio.create_task(emit_log(client, LogPacket(
        packet_id=str(uuid.uuid4()), correlation_id=cid,
        service="inventory", trace_hop=2,
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        timestamp_epoch=time.time(), level="INFO",
        event_type="downstream_call", http_method="POST", http_path="/reserve",
        downstream_url=f"{PAYMENT_URL}/charge",
        payload_hash=payload_hash, metadata={}
    )))

    try:
        resp = await client.post(
            f"{PAYMENT_URL}/charge",
            json=downstream_body,
            headers={"X-Correlation-ID": cid}
        )
        latency = (time.time() - start) * 1000
        level = "ERROR" if resp.status_code >= 400 else "INFO"
        asyncio.create_task(emit_log(client, LogPacket(
            packet_id=str(uuid.uuid4()), correlation_id=cid,
            service="inventory", trace_hop=2,
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            timestamp_epoch=time.time(), level=level,
            event_type="response_sent", http_method="POST", http_path="/reserve",
            http_status=resp.status_code, latency_ms=latency,
            downstream_url=f"{PAYMENT_URL}/charge",
            downstream_status=resp.status_code,
            error_message=resp.text if level == "ERROR" else None,
            payload_hash=payload_hash, metadata={}
        )))
        return JSONResponse(content=resp.json(), status_code=resp.status_code)
    except httpx.HTTPError as e:
        latency = (time.time() - start) * 1000
        asyncio.create_task(emit_log(client, LogPacket(
            packet_id=str(uuid.uuid4()), correlation_id=cid,
            service="inventory", trace_hop=2,
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            timestamp_epoch=time.time(), level="ERROR",
            event_type="response_sent", http_method="POST", http_path="/reserve",
            http_status=503, latency_ms=latency,
            downstream_url=f"{PAYMENT_URL}/charge",
            error_message=str(e), payload_hash=payload_hash, metadata={}
        )))
        return JSONResponse(content={"error": str(e)}, status_code=503)
