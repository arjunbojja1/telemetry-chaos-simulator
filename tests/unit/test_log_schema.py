import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services"))

import pytest
from pydantic import ValidationError
from shared.log_schema import LogPacket
import uuid, time

def make_valid_packet(**overrides):
    base = {
        "packet_id": str(uuid.uuid4()),
        "correlation_id": str(uuid.uuid4()),
        "service": "order",
        "trace_hop": 1,
        "timestamp_utc": "2026-05-31T12:00:00.000Z",
        "timestamp_epoch": time.time(),
        "level": "INFO",
        "event_type": "request_received",
        "http_method": "POST",
        "http_path": "/orders",
        "http_status": None,
        "latency_ms": None,
        "downstream_url": None,
        "downstream_status": None,
        "fault_type": None,
        "fault_detail": None,
        "payload_hash": None,
        "error_message": None,
        "metadata": {},
    }
    base.update(overrides)
    return base

def test_valid_packet_constructs():
    p = LogPacket(**make_valid_packet())
    assert p.service == "order"
    assert p.metadata == {}

def test_valid_packet_json_round_trip():
    p = LogPacket(**make_valid_packet())
    j = p.model_dump_json()
    p2 = LogPacket.model_validate_json(j)
    assert p.packet_id == p2.packet_id

def test_missing_correlation_id_raises():
    data = make_valid_packet()
    del data["correlation_id"]
    with pytest.raises(ValidationError):
        LogPacket(**data)

def test_invalid_service_raises():
    with pytest.raises(ValidationError):
        LogPacket(**make_valid_packet(service="bogus"))

def test_invalid_event_type_raises():
    with pytest.raises(ValidationError):
        LogPacket(**make_valid_packet(event_type="unknown"))

def test_nullable_fields_accept_none():
    p = LogPacket(**make_valid_packet(
        latency_ms=None, fault_type=None, error_message=None,
        http_status=None, downstream_url=None
    ))
    assert p.latency_ms is None

def test_all_17_fields_present_in_dict():
    p = LogPacket(**make_valid_packet())
    d = p.model_dump()
    expected = {
        "packet_id","correlation_id","service","trace_hop","timestamp_utc",
        "timestamp_epoch","level","event_type","http_method","http_path",
        "http_status","latency_ms","downstream_url","downstream_status",
        "fault_type","fault_detail","payload_hash","error_message","metadata"
    }
    assert expected.issubset(set(d.keys()))
