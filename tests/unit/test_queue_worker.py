import sys, os

_SERVICES_PATH = os.path.join(os.path.dirname(__file__), "../../services")
_TELEMETRY_PATH = os.path.join(os.path.dirname(__file__), "../../services/telemetry")

def _use_telemetry_app():
    for _k in list(sys.modules.keys()):
        if _k == "app" or _k.startswith("app."):
            del sys.modules[_k]
    for p in [_SERVICES_PATH, _TELEMETRY_PATH]:
        if p in sys.path:
            sys.path.remove(p)
        sys.path.insert(0, p)

if _SERVICES_PATH not in sys.path:
    sys.path.insert(0, _SERVICES_PATH)
if _TELEMETRY_PATH not in sys.path:
    sys.path.insert(0, _TELEMETRY_PATH)

import asyncio, uuid, time, pytest, json
from unittest.mock import AsyncMock, patch
from shared.log_schema import LogPacket

def make_packet(cid, service="order", trace_hop=1, level="INFO", latency_ms=None):
    return LogPacket(
        packet_id=str(uuid.uuid4()), correlation_id=cid,
        service=service, trace_hop=trace_hop,
        timestamp_utc="2026-05-31T12:00:00Z", timestamp_epoch=time.time(),
        level=level, event_type="response_sent",
        http_method="POST", http_path="/orders",
        latency_ms=latency_ms, metadata={}
    )

@pytest.mark.asyncio
async def test_packet_is_stored_in_correlation_store():
    _use_telemetry_app()
    from app import correlation_store, queue_worker, broadcaster
    correlation_store.STORE.clear()
    q = asyncio.Queue()
    cid = "test-cid-worker-1"
    pkt = make_packet(cid)
    await q.put(pkt)
    await q.put(None)  # sentinel to stop worker after 1 packet

    async def run_one():
        item = await q.get()
        if item is None:
            return
        await queue_worker.process_packet(item)

    await run_one()
    assert cid in correlation_store.STORE
    assert len(correlation_store.STORE[cid]) == 1

@pytest.mark.asyncio
async def test_broadcast_called_on_packet():
    _use_telemetry_app()
    from app import correlation_store, queue_worker
    correlation_store.STORE.clear()
    cid = "test-cid-worker-2"
    pkt = make_packet(cid)

    with patch("app.queue_worker.broadcaster") as mock_bc:
        mock_bc.broadcast = AsyncMock()
        await queue_worker.process_packet(pkt)
        mock_bc.broadcast.assert_called_once()
        call_arg = mock_bc.broadcast.call_args[0][0]
        msg = json.loads(call_arg)
        assert msg["type"] == "log_packet"
        assert msg["packet"]["correlation_id"] == cid

@pytest.mark.asyncio
async def test_repeated_anomaly_is_broadcast_once():
    _use_telemetry_app()
    from app import correlation_store, queue_worker
    correlation_store.STORE.clear()
    correlation_store.ALL_PACKETS.clear()
    queue_worker.EMITTED_ANOMALIES.clear()
    cid = "test-cid-worker-dedupe"

    with patch("app.queue_worker.broadcaster") as mock_bc:
        mock_bc.broadcast = AsyncMock()
        await queue_worker.process_packet(make_packet(cid, latency_ms=2500))
        await queue_worker.process_packet(make_packet(cid, latency_ms=2600))

        first = json.loads(mock_bc.broadcast.call_args_list[0][0][0])
        second = json.loads(mock_bc.broadcast.call_args_list[1][0][0])
        assert len(first["anomalies"]) == 1
        assert second["anomalies"] == []

def test_anomaly_can_be_emitted_after_dedupe_window(monkeypatch):
    _use_telemetry_app()
    from app import queue_worker
    from app.anomaly_detector import AnomalyEvent

    queue_worker.EMITTED_ANOMALIES.clear()
    anomaly = AnomalyEvent(
        anomaly_id="anomaly-id",
        rule_name="SUSTAINED_ERROR_RATE",
        severity="high",
        correlation_id="global",
        detected_at_epoch=100,
        detail={"service": "order"},
    )
    times = iter([100.0, 161.0])
    monkeypatch.setattr(queue_worker.time, "time", lambda: next(times))

    assert queue_worker._deduplicate([anomaly]) == [anomaly]
    assert queue_worker._deduplicate([anomaly]) == [anomaly]
