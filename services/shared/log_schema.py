from __future__ import annotations
from typing import Optional, Literal
from pydantic import BaseModel, Field

class LogPacket(BaseModel):
    packet_id: str
    correlation_id: str
    service: Literal["order", "inventory", "payment"]
    trace_hop: int
    timestamp_utc: str
    timestamp_epoch: float
    level: Literal["INFO", "WARNING", "ERROR"]
    event_type: Literal[
        "request_received", "downstream_call", "response_sent",
        "fault_applied", "anomaly_detected"
    ]
    http_method: str
    http_path: str
    http_status: Optional[int] = None
    latency_ms: Optional[float] = None
    downstream_url: Optional[str] = None
    downstream_status: Optional[int] = None
    fault_type: Optional[Literal["latency_spike", "schema_corruption", "network_drop"]] = None
    fault_detail: Optional[dict] = None
    payload_hash: Optional[str] = None
    error_message: Optional[str] = None
    metadata: dict = Field(default_factory=dict)
