#!/usr/bin/env python3
import asyncio
import json
import time
import uuid

import httpx
import websockets


async def main():
    correlation_id = str(uuid.uuid4())
    scenario_id = str(uuid.uuid4())
    scenario_url = f"http://localhost:8004/scenarios/{scenario_id}"

    async with httpx.AsyncClient(timeout=15) as client:
        async with websockets.connect("ws://localhost:8005/ws") as websocket:
            response = await client.post(
                "http://localhost:8004/scenarios",
                json={
                    "scenario_id": scenario_id,
                    "target_service": "order",
                    "fault_type": "latency_spike",
                    "min_delay_ms": 2100,
                    "max_delay_ms": 2100,
                    "duration_seconds": 10,
                },
            )
            response.raise_for_status()
            await asyncio.sleep(1.2)

            started = time.perf_counter()
            request_task = asyncio.create_task(client.post(
                "http://localhost:8001/orders",
                json={"item_id": "mttd-measurement", "quantity": 1},
                headers={"X-Correlation-ID": correlation_id},
            ))

            result = None
            try:
                async with asyncio.timeout(15):
                    while result is None:
                        message = json.loads(await websocket.recv())
                        packet = message.get("packet", {})
                        if (
                            packet.get("correlation_id") == correlation_id
                            and message.get("mttd_ms") is not None
                        ):
                            result = {
                                "correlation_id": correlation_id,
                                "mttd_ms": round(message["mttd_ms"], 2),
                                "wall_clock_ms": round(
                                    (time.perf_counter() - started) * 1000, 2
                                ),
                                "anomalies": [
                                    anomaly["rule_name"]
                                    for anomaly in message.get("anomalies", [])
                                ],
                            }
                await request_task
            finally:
                await client.delete(scenario_url)

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
