#!/usr/bin/env python3
import argparse
import asyncio
import json
import statistics
import time

import httpx


def percentile(values, percent):
    index = min(len(values) - 1, round((len(values) - 1) * percent))
    return values[index]


async def run(url, request_count, concurrency):
    semaphore = asyncio.Semaphore(concurrency)
    latencies = []
    status_counts = {}

    async with httpx.AsyncClient(timeout=20) as client:
        async def send(index):
            async with semaphore:
                started = time.perf_counter()
                response = await client.post(
                    url,
                    json={"item_id": f"benchmark-{index}", "quantity": 1},
                )
                latencies.append((time.perf_counter() - started) * 1000)
                status_counts[response.status_code] = status_counts.get(response.status_code, 0) + 1

        started = time.perf_counter()
        await asyncio.gather(*(send(index) for index in range(request_count)))
        elapsed = time.perf_counter() - started

    ordered = sorted(latencies)
    return {
        "requests": request_count,
        "concurrency": concurrency,
        "elapsed_seconds": round(elapsed, 3),
        "throughput_rps": round(request_count / elapsed, 2),
        "latency_ms": {
            "mean": round(statistics.fmean(ordered), 2),
            "p50": round(percentile(ordered, 0.50), 2),
            "p95": round(percentile(ordered, 0.95), 2),
            "p99": round(percentile(ordered, 0.99), 2),
        },
        "status_counts": status_counts,
    }


def main():
    parser = argparse.ArgumentParser(description="Benchmark the order service chain")
    parser.add_argument("--url", default="http://localhost:8001/orders")
    parser.add_argument("--requests", type=int, default=200)
    parser.add_argument("--concurrency", type=int, default=20)
    args = parser.parse_args()
    if args.requests < 1 or args.concurrency < 1:
        parser.error("requests and concurrency must be positive")
    print(json.dumps(asyncio.run(run(args.url, args.requests, args.concurrency)), indent=2))


if __name__ == "__main__":
    main()
