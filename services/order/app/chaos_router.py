from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional, List
from . import chaos_state

router = APIRouter()

class FaultConfigRequest(BaseModel):
    fault_type: Optional[str] = None
    enabled: bool = False
    min_delay_ms: float = 0.0
    max_delay_ms: float = 0.0
    drop_probability: float = 0.0
    corrupt_fields: List[str] = []

@router.post("/admin/chaos")
async def set_fault(payload: FaultConfigRequest):
    chaos_state.ACTIVE_FAULT.update(payload.model_dump())
    return {"status": "ok"}

@router.get("/admin/chaos")
async def get_fault():
    return chaos_state.ACTIVE_FAULT
