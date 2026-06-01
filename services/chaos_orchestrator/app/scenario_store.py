from typing import Dict
from pydantic import BaseModel
from typing import Optional, List

class Scenario(BaseModel):
    scenario_id: str
    target_service: str       # "order" | "inventory" | "payment"
    fault_type: Optional[str] = None  # "latency_spike" | "schema_corruption" | "network_drop"
    enabled: bool = True
    min_delay_ms: float = 0.0
    max_delay_ms: float = 0.0
    drop_probability: float = 0.0
    corrupt_fields: List[str] = []

    def to_fault_config_dict(self) -> dict:
        return {
            "fault_type": self.fault_type,
            "enabled": self.enabled,
            "min_delay_ms": self.min_delay_ms,
            "max_delay_ms": self.max_delay_ms,
            "drop_probability": self.drop_probability,
            "corrupt_fields": self.corrupt_fields,
        }

active_scenarios: Dict[str, Scenario] = {}
