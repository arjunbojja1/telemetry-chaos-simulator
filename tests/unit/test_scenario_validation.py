import importlib.util
import os

import pytest
from pydantic import ValidationError

SCENARIO_STORE_PATH = os.path.join(
    os.path.dirname(__file__),
    "../../services/chaos_orchestrator/app/scenario_store.py",
)
spec = importlib.util.spec_from_file_location("scenario_store_under_test", SCENARIO_STORE_PATH)
scenario_store = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scenario_store)
Scenario = scenario_store.Scenario


def test_latency_scenario_requires_valid_delay_range():
    with pytest.raises(ValidationError):
        Scenario(
            target_service="order",
            fault_type="latency_spike",
            min_delay_ms=2000,
            max_delay_ms=1000,
        )


def test_network_drop_probability_is_bounded():
    with pytest.raises(ValidationError):
        Scenario(
            target_service="order",
            fault_type="network_drop",
            drop_probability=1.1,
        )


def test_schema_corruption_requires_fields():
    with pytest.raises(ValidationError):
        Scenario(
            target_service="inventory",
            fault_type="schema_corruption",
        )


def test_scenario_expires_after_duration():
    scenario = Scenario(
        target_service="payment",
        fault_type="network_drop",
        drop_probability=1,
        duration_seconds=5,
        created_at_epoch=100,
    )
    assert scenario.is_expired(now=104.9) is False
    assert scenario.is_expired(now=105) is True
