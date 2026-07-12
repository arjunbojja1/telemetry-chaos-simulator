import asyncio
import json
import time
from shared.log_schema import LogPacket
from . import correlation_store, broadcaster, mttd_tracker
from .anomaly_detector import evaluate, evaluate_global

GLOBAL_EVAL_COUNTER = 0
ANOMALY_DEDUPE_TTL_SECONDS = 60.0
EMITTED_ANOMALIES: dict[str, dict[str, float]] = {}


def _deduplicate(anomalies):
    now = time.time()
    cutoff = now - ANOMALY_DEDUPE_TTL_SECONDS
    for scope, keys in list(EMITTED_ANOMALIES.items()):
        active = {key: emitted_at for key, emitted_at in keys.items() if emitted_at > cutoff}
        if active:
            EMITTED_ANOMALIES[scope] = active
        else:
            EMITTED_ANOMALIES.pop(scope, None)

    unique = []
    for anomaly in anomalies:
        scope = anomaly.correlation_id
        detail_scope = anomaly.detail.get("service", "")
        key = f"{anomaly.rule_name}:{detail_scope}"
        emitted = EMITTED_ANOMALIES.setdefault(scope, {})
        if emitted.get(key, 0) > cutoff:
            continue
        emitted[key] = now
        unique.append(anomaly)

    while len(EMITTED_ANOMALIES) > correlation_store.MAX_CORRELATIONS:
        oldest_scope = next(iter(EMITTED_ANOMALIES))
        EMITTED_ANOMALIES.pop(oldest_scope)
    return unique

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
    anomalies = _deduplicate(anomalies)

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
