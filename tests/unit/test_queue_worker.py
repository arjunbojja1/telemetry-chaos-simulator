import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/telemetry"))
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
