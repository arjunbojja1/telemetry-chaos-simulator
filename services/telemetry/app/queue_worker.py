import asyncio
import json
import time
from shared.log_schema import LogPacket
from . import correlation_store, broadcaster, mttd_tracker
from .anomaly_detector import evaluate, evaluate_global

GLOBAL_EVAL_COUNTER = 0

async def process_packet(packet: LogPacket) -> None:
    global GLOBAL_EVAL_COUNTER
    correlation_store.append(packet)

    if packet.fault_type is not None and packet.event_type == "fault_applied":
        mttd_tracker.record_fault_start(packet.correlation_id, packet.timestamp_epoch)

    anomalies = evaluate(packet.correlation_id, correlation_store.STORE[packet.correlation_id])

    GLOBAL_EVAL_COUNTER += 1
    if GLOBAL_EVAL_COUNTER % 10 == 0:
        global_anomalies = evaluate_global(correlation_store.ALL_PACKETS)
        anomalies.extend(global_anomalies)

    for anomaly in anomalies:
        if anomaly.correlation_id != "global":
            mttd_tracker.record_detection(anomaly.correlation_id, anomaly.detected_at_epoch)

    mttd = mttd_tracker.get_mttd(packet.correlation_id)
    message = json.dumps({
        "type": "log_packet",
        "packet": json.loads(packet.model_dump_json()),
        "anomalies": [a.to_dict() for a in anomalies],
        "mttd_ms": mttd,
    })
    await broadcaster.broadcast(message)

async def run_worker(queue: asyncio.Queue) -> None:
    while True:
        packet = await queue.get()
        try:
            await process_packet(packet)
        finally:
            queue.task_done()
