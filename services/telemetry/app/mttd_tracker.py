import os
from collections import OrderedDict
from typing import Optional

# _store[cid] = {"fault_start": float, "detected_at": float | None}
MAX_MTTD_RECORDS = int(os.getenv("MAX_MTTD_RECORDS", "2000"))
_store: OrderedDict = OrderedDict()

def record_fault_start(correlation_id: str, fault_epoch: float) -> None:
    if correlation_id not in _store:
        _store[correlation_id] = {"fault_start": fault_epoch, "detected_at": None}
    _store.move_to_end(correlation_id)
    while len(_store) > MAX_MTTD_RECORDS:
        _store.popitem(last=False)

def record_detection(correlation_id: str, detection_epoch: float) -> None:
    if correlation_id not in _store:
        return
    if _store[correlation_id]["detected_at"] is None:  # only record first detection
        _store[correlation_id]["detected_at"] = detection_epoch
    _store.move_to_end(correlation_id)

def get_mttd(correlation_id: str) -> Optional[float]:
    entry = _store.get(correlation_id)
    if entry is None or entry["detected_at"] is None:
        return None
    return (entry["detected_at"] - entry["fault_start"]) * 1000  # ms
