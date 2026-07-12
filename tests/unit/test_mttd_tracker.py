import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/telemetry"))
import pytest, time
from app.mttd_tracker import record_fault_start, record_detection, get_mttd, _store

def setup_function():
    _store.clear()

def test_mttd_none_before_detection():
    record_fault_start("cid-1", fault_epoch=1000.0)
    assert get_mttd("cid-1") is None

def test_mttd_computed_correctly():
    record_fault_start("cid-2", fault_epoch=1000.0)
    record_detection("cid-2", detection_epoch=1003.5)
    assert get_mttd("cid-2") == pytest.approx(3500.0, abs=1)

def test_mttd_not_overwritten_on_second_detection():
    record_fault_start("cid-3", fault_epoch=1000.0)
    record_detection("cid-3", detection_epoch=1002.0)
    record_detection("cid-3", detection_epoch=1005.0)  # should not overwrite
    assert get_mttd("cid-3") == pytest.approx(2000.0, abs=1)

def test_unknown_cid_returns_none():
    assert get_mttd("nonexistent") is None

def test_store_evicts_oldest_record(monkeypatch):
    monkeypatch.setitem(record_fault_start.__globals__, "MAX_MTTD_RECORDS", 2)
    record_fault_start("oldest", fault_epoch=1000.0)
    record_fault_start("middle", fault_epoch=1001.0)
    record_fault_start("newest", fault_epoch=1002.0)
    assert list(_store) == ["middle", "newest"]
