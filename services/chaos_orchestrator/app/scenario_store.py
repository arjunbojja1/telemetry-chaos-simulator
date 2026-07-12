import time
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field, model_validator

class Scenario(BaseModel):
    scenario_id: Optional[str] = None
    target_service: Literal["order", "inventory", "payment"]
    fault_type: Literal["latency_spike", "schema_corruption", "network_drop"]
    enabled: bool = True
    min_delay_ms: float = Field(default=0.0, ge=0, le=10_000)
    max_delay_ms: float = Field(default=0.0, ge=0, le=10_000)
    drop_probability: float = Field(default=0.0, ge=0, le=1)
    corrupt_fields: List[str] = Field(default_factory=list)
    duration_seconds: int = Field(default=60, ge=5, le=3600)
    created_at_epoch: float = Field(default_factory=time.time)

    @model_validator(mode="after")
    def validate_fault_configuration(self):
        if self.fault_type == "latency_spike":
            if self.min_delay_ms <= 0 or self.max_delay_ms < self.min_delay_ms:
                raise ValueError("latency_spike requires 0 < min_delay_ms <= max_delay_ms")
        elif self.fault_type == "network_drop" and self.drop_probability <= 0:
            raise ValueError("network_drop requires drop_probability > 0")
        elif self.fault_type == "schema_corruption" and not self.corrupt_fields:
            raise ValueError("schema_corruption requires at least one corrupt field")
        return self

    def is_expired(self, now: Optional[float] = None) -> bool:
        return (now or time.time()) >= self.created_at_epoch + self.duration_seconds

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
