import asyncio
import logging
import random
import time
import uuid
from datetime import datetime, timezone

import httpx
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from .log_schema import LogPacket

logger = logging.getLogger(__name__)


class ChaosMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, *, service, trace_hop, fault_state, telemetry_url):
        super().__init__(app)
        self.service = service
        self.trace_hop = trace_hop
        self.fault_state = fault_state
        self.telemetry_url = telemetry_url

    async def _emit(self, request: Request, packet: LogPacket) -> None:
        try:
            await request.app.state.http_client.post(
                f"{self.telemetry_url}/ingest",
                content=packet.model_dump_json(),
                headers={"Content-Type": "application/json"},
                timeout=1.0,
            )
        except httpx.HTTPError as exc:
            logger.warning("Failed to emit fault telemetry: %s", exc)

    def _packet(self, request: Request, **fields) -> LogPacket:
        now = time.time()
        return LogPacket(
            packet_id=str(uuid.uuid4()),
            correlation_id=request.state.correlation_id,
            service=self.service,
            trace_hop=self.trace_hop,
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            timestamp_epoch=now,
            http_method=request.method,
            http_path=request.url.path,
            metadata={},
            **fields,
        )

    async def dispatch(self, request: Request, call_next):
        if request.url.path in {"/health", "/admin/chaos"}:
            return await call_next(request)

        fault = self.fault_state.ACTIVE_FAULT
        if not fault["enabled"]:
            return await call_next(request)

        fault_type = fault["fault_type"]
        if fault_type == "network_drop" and random.random() < fault["drop_probability"]:
            detail = {"drop_probability": fault["drop_probability"]}
            asyncio.create_task(self._emit(request, self._packet(
                request,
                level="WARNING",
                event_type="fault_applied",
                fault_type="network_drop",
                fault_detail=detail,
            )))
            asyncio.create_task(self._emit(request, self._packet(
                request,
                level="ERROR",
                event_type="response_sent",
                http_status=503,
                fault_type="network_drop",
                fault_detail=detail,
                error_message="chaos_drop",
            )))
            return JSONResponse(
                status_code=503,
                content={"error": "chaos_drop", "fault_type": "network_drop"},
            )

        if fault_type == "latency_spike":
            delay_ms = random.uniform(fault["min_delay_ms"], fault["max_delay_ms"])
            request.state.injected_latency_ms = delay_ms
            asyncio.create_task(self._emit(request, self._packet(
                request,
                level="WARNING",
                event_type="fault_applied",
                fault_type="latency_spike",
                fault_detail={"delay_ms": round(delay_ms, 1)},
            )))
            await asyncio.sleep(delay_ms / 1000)

        return await call_next(request)
