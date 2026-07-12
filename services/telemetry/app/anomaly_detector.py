from __future__ import annotations
import uuid, time
from dataclasses import dataclass, field
from typing import Iterable, List
from shared.log_schema import LogPacket

@dataclass
class AnomalyEvent:
    anomaly_id: str
    rule_name: str
    severity: str      # "low" | "medium" | "high" | "critical"
    correlation_id: str
    detected_at_epoch: float
    detail: dict = field(default_factory=dict)

    def to_dict(self):
        return {
            "anomaly_id": self.anomaly_id,
            "rule_name": self.rule_name,
            "severity": self.severity,
            "correlation_id": self.correlation_id,
            "detected_at_epoch": self.detected_at_epoch,
            "detail": self.detail,
        }

def _make(rule: str, severity: str, cid: str, detail: dict) -> AnomalyEvent:
    return AnomalyEvent(
        anomaly_id=str(uuid.uuid4()),
        rule_name=rule,
        severity=severity,
        correlation_id=cid,
        detected_at_epoch=time.time(),
        detail=detail,
    )

def evaluate(correlation_id: str, packets: Iterable[LogPacket]) -> List[AnomalyEvent]:
    anomalies: List[AnomalyEvent] = []
    sorted_pkts = sorted(packets, key=lambda p: p.timestamp_epoch)

    # Rule 1: CASCADE_FAILURE_PROPAGATION
    # Two consecutive error hops within 500ms
    error_pkts = sorted(
        [p for p in sorted_pkts if p.level == "ERROR"],
        key=lambda p: p.trace_hop
    )
    for i in range(len(error_pkts) - 1):
        a, b = error_pkts[i], error_pkts[i + 1]
        if b.trace_hop == a.trace_hop + 1:
            gap_ms = (b.timestamp_epoch - a.timestamp_epoch) * 1000
            if 0 <= gap_ms <= 500:
                anomalies.append(_make(
                    "CASCADE_FAILURE_PROPAGATION", "critical", correlation_id,
                    {"error_hops": [a.trace_hop, b.trace_hop], "gap_ms": round(gap_ms, 1)}
                ))
                break

    # Rule 2: LATENCY_SPIKE_DETECTED
    max_latency = max((p.latency_ms for p in sorted_pkts if p.latency_ms is not None), default=None)
    if sorted_pkts:
        span_ms = (sorted_pkts[-1].timestamp_epoch - sorted_pkts[0].timestamp_epoch) * 1000
    else:
        span_ms = 0
    if max_latency is not None and max_latency > 2000:
        severity = "critical" if max_latency > 5000 else "high"
        anomalies.append(_make(
            "LATENCY_SPIKE_DETECTED", severity, correlation_id,
            {"max_latency_ms": round(max_latency, 1), "chain_span_ms": round(span_ms, 1)}
        ))
    elif span_ms > 3000:
        anomalies.append(_make(
            "LATENCY_SPIKE_DETECTED", "high", correlation_id,
            {"max_latency_ms": None, "chain_span_ms": round(span_ms, 1)}
        ))

    # Rule 3: SCHEMA_CORRUPTION_TRAIL
    corrupted = [p for p in sorted_pkts if p.fault_type == "schema_corruption"]
    downstream_errors = [
        p for p in sorted_pkts
        if p.level == "ERROR"
        and corrupted
        and p.timestamp_epoch >= corrupted[0].timestamp_epoch
    ]
    if len(corrupted) >= 2 or (corrupted and downstream_errors):
        anomalies.append(_make(
            "SCHEMA_CORRUPTION_TRAIL", "high", correlation_id,
            {
                "corrupted_hops": [p.trace_hop for p in corrupted],
                "error_hops": [p.trace_hop for p in downstream_errors],
            }
        ))

    return anomalies

# Rule 4: SUSTAINED_ERROR_RATE — evaluated globally by queue_worker
def evaluate_global(all_packets: Iterable[LogPacket], window_seconds: float = 60.0) -> List[AnomalyEvent]:
    anomalies = []
    cutoff = time.time() - window_seconds
    recent = [p for p in all_packets if p.timestamp_epoch >= cutoff]
    services = set(p.service for p in recent)
    for svc in services:
        svc_pkts = [p for p in recent if p.service == svc]
        if len(svc_pkts) < 10:
            continue
        errors = sum(1 for p in svc_pkts if p.level == "ERROR")
        rate = errors / len(svc_pkts)
        if rate > 0.3:
            severity = "high" if rate > 0.6 else "medium"
            anomalies.append(_make(
                "SUSTAINED_ERROR_RATE", severity, "global",
                {"service": svc, "error_rate": round(rate, 3),
                 "errors": errors, "total": len(svc_pkts),
                 "window_seconds": window_seconds}
            ))
    return anomalies
