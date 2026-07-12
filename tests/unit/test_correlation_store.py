import importlib.util
import os
import time
import uuid

from shared.log_schema import LogPacket

CORRELATION_STORE_PATH = os.path.join(
    os.path.dirname(__file__),
    "../../services/telemetry/app/correlation_store.py",
)


def make_packet(correlation_id):
    return LogPacket(
        packet_id=str(uuid.uuid4()),
        correlation_id=correlation_id,
        service="order",
        trace_hop=1,
        timestamp_utc="2026-07-12T00:00:00Z",
        timestamp_epoch=time.time(),
        level="INFO",
        event_type="response_sent",
        http_method="POST",
        http_path="/orders",
    )


def test_store_evicts_oldest_correlation(monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "correlation_store_under_test", CORRELATION_STORE_PATH
    )
    correlation_store = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(correlation_store)

    correlation_store.STORE.clear()
    monkeypatch.setattr(correlation_store, "MAX_CORRELATIONS", 2)
    correlation_store.append(make_packet("oldest"))
    correlation_store.append(make_packet("middle"))
    correlation_store.append(make_packet("newest"))

    assert list(correlation_store.STORE) == ["middle", "newest"]
