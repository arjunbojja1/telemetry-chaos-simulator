import asyncio
import random
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from . import chaos_state

class ChaosMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        fault = chaos_state.ACTIVE_FAULT
        if not fault["enabled"]:
            return await call_next(request)

        ft = fault["fault_type"]

        if ft == "network_drop":
            if random.random() < fault["drop_probability"]:
                return JSONResponse(
                    status_code=503,
                    content={"error": "chaos_drop", "fault_type": "network_drop"}
                )

        if ft == "latency_spike":
            delay = random.uniform(
                fault["min_delay_ms"] / 1000,
                fault["max_delay_ms"] / 1000
            )
            await asyncio.sleep(delay)

        return await call_next(request)
