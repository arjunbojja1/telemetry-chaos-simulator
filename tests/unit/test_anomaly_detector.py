import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/telemetry"))
import pytest
import time, uuid
from shared.log_schema import LogPacket
from app.anomaly_detector import evaluate, AnomalyEvent

def make_packet(service, trace_hop, level="INFO", event_type="response_sent",
                latency_ms=None, fault_type=None, offset_secs=0):
    now = time.time() + offset_secs
    return LogPacket(
        packet_id=str(uuid.uuid4()), correlation_id="test-cid-001",
        service=service, trace_hop=trace_hop,
        timestamp_utc="2026-05-31T12:00:00Z", timestamp_epoch=now,
        level=level, event_type=event_type,
        http_method="POST", http_path="/orders",
        latency_ms=latency_ms, fault_type=fault_type, metadata={}
    )

def test_cascade_two_consecutive_error_hops_fires():
    packets = [
        make_packet("order", 1, level="ERROR", offset_secs=0),
        make_packet("inventory", 2, level="ERROR", offset_secs=0.2),
    ]
    anomalies = evaluate("test-cid-001", packets)
    rule_names = [a.rule_name for a in anomalies]
    assert "CASCADE_FAILURE_PROPAGATION" in rule_names

def test_cascade_non_consecutive_hops_no_fire():
    packets = [
        make_packet("order", 1, level="ERROR", offset_secs=0),
        make_packet("inventory", 2, level="INFO", offset_secs=0.1),
        make_packet("payment", 3, level="ERROR", offset_secs=0.2),
    ]
    anomalies = evaluate("test-cid-001", packets)
    rule_names = [a.rule_name for a in anomalies]
    assert "CASCADE_FAILURE_PROPAGATION" not in rule_names

def test_cascade_gap_over_500ms_no_fire():
    packets = [
        make_packet("order", 1, level="ERROR", offset_secs=0),
        make_packet("inventory", 2, level="ERROR", offset_secs=0.6),  # 600ms gap
    ]
    anomalies = evaluate("test-cid-001", packets)
    rule_names = [a.rule_name for a in anomalies]
    assert "CASCADE_FAILURE_PROPAGATION" not in rule_names

def test_cascade_negative_gap_no_fire():
    packets = [
        make_packet("order", 1, level="ERROR", offset_secs=0.2),
        make_packet("inventory", 2, level="ERROR", offset_secs=0),
    ]
    anomalies = evaluate("test-cid-001", packets)
    rule_names = [a.rule_name for a in anomalies]
    assert "CASCADE_FAILURE_PROPAGATION" not in rule_names

def test_latency_spike_above_2000ms_fires():
    packets = [make_packet("order", 1, latency_ms=2500)]
    anomalies = evaluate("test-cid-001", packets)
    rule_names = [a.rule_name for a in anomalies]
    assert "LATENCY_SPIKE_DETECTED" in rule_names

def test_latency_spike_above_5000ms_is_critical():
    packets = [make_packet("order", 1, latency_ms=5500)]
    anomalies = evaluate("test-cid-001", packets)
    a = next(x for x in anomalies if x.rule_name == "LATENCY_SPIKE_DETECTED")
    assert a.severity == "critical"

def test_latency_spike_below_2000ms_no_fire():
    packets = [make_packet("order", 1, latency_ms=500)]
    anomalies = evaluate("test-cid-001", packets)
    rule_names = [a.rule_name for a in anomalies]
    assert "LATENCY_SPIKE_DETECTED" not in rule_names

def test_latency_chain_span_over_3000ms_fires():
    packets = [
        make_packet("order", 1, offset_secs=0),
        make_packet("inventory", 2, offset_secs=1.5),
        make_packet("payment", 3, offset_secs=3.2),  # 3200ms span
    ]
    anomalies = evaluate("test-cid-001", packets)
    rule_names = [a.rule_name for a in anomalies]
    assert "LATENCY_SPIKE_DETECTED" in rule_names

def test_schema_corruption_single_no_fire():
    packets = [make_packet("order", 1, fault_type="schema_corruption")]
    anomalies = evaluate("test-cid-001", packets)
    rule_names = [a.rule_name for a in anomalies]
    assert "SCHEMA_CORRUPTION_TRAIL" not in rule_names

def test_schema_corruption_two_packets_fires():
    packets = [
        make_packet("order", 1, fault_type="schema_corruption"),
        make_packet("inventory", 2, fault_type="schema_corruption"),
    ]
    anomalies = evaluate("test-cid-001", packets)
    rule_names = [a.rule_name for a in anomalies]
    assert "SCHEMA_CORRUPTION_TRAIL" in rule_names

def test_schema_corruption_followed_by_error_fires():
    packets = [
        make_packet("order", 1, fault_type="schema_corruption", offset_secs=0),
        make_packet("order", 1, level="ERROR", offset_secs=0.1),
    ]
    anomalies = evaluate("test-cid-001", packets)
    rule_names = [a.rule_name for a in anomalies]
    assert "SCHEMA_CORRUPTION_TRAIL" in rule_names
