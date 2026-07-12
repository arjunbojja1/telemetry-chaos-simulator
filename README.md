# Telemetry Chaos Simulator

A full-stack chaos engineering platform that injects real faults into a live microservice chain and streams telemetry to a React dashboard in real time. Built to demonstrate distributed systems observability, fault injection patterns, and anomaly detection.

[![CI](https://github.com/arjunbojja1/telemetry-chaos-simulator/actions/workflows/ci.yml/badge.svg)](https://github.com/arjunbojja1/telemetry-chaos-simulator/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB)
![React](https://img.shields.io/badge/React-18-61DAFB)
![License](https://img.shields.io/badge/license-MIT-green)

## Dashboard

### Healthy traffic

The dashboard reconstructs correlated request paths while the built-in load generator sends 10 RPS through the order, inventory, and payment services.

![Telemetry dashboard processing healthy traffic](docs/assets/dashboard-overview.png)

### Fault detection

An active latency scenario produces warning telemetry, highlights affected incidents, and reports per-request MTTD as anomalies are detected.

![Latency spike incidents with anomaly badges and MTTD](docs/assets/incident-detection.png)

## What This Demonstrates

- End-to-end correlation IDs across a three-service synchronous request chain
- Runtime fault injection with bounded inputs, automatic expiry, and safe control-plane bypass
- Backpressure-aware asynchronous telemetry ingestion using `asyncio.Queue`
- Stateful anomaly detection for cascades, latency spikes, schema corruption, and sustained error rates
- Live incident reconstruction and MTTD reporting over WebSockets
- Containerized integration testing and separate backend/frontend CI gates

---

## Architecture

```
Frontend (React)  ──POST /scenarios──►  Chaos Orchestrator (8004)
                                              │
                                         1s push loop
                                              │
                                     POST /admin/chaos
                                    ┌─────────┼──────────┐
                                    ▼         ▼          ▼
                             Order (8001) Inventory Payment
                                    │       (8002)  (8003)
                                    └─────────┼──────────┘
                                              │
                                        LogPacket stream
                                              │
                                    POST /ingest (fire-and-forget)
                                              ▼
                                    Telemetry Engine (8005)
                                    asyncio.Queue → anomaly detector
                                              │
                                        WebSocket /ws
                                              │
                                    React TelemetryContext
                                              ▼
                                    DiagnosticTimeline + LogStream
```

### Services

| Service | Port | Role |
|---|---|---|
| order-service | 8001 | Entry point — receives orders, calls inventory |
| inventory-service | 8002 | Reserves stock, calls payment |
| payment-service | 8003 | Terminal service — charges and responds |
| chaos-orchestrator | 8004 | Pushes fault configs to services every second |
| telemetry-engine | 8005 | Ingests logs, detects anomalies, broadcasts via WebSocket |
| frontend | 3000 | React dashboard |

### Request Chain

Every `POST /orders` travels `order → inventory → payment`. Each hop emits structured `LogPacket` telemetry to the telemetry engine, which runs anomaly detection rules and pushes results to connected WebSocket clients.

---

## Tech Stack

- **Backend:** Python 3.12, FastAPI 0.111, uvicorn, httpx, Pydantic v2, asyncio
- **Frontend:** React 18, Vite, Tailwind CSS, axios
- **Infrastructure:** Docker Compose, nginx
- **Testing:** pytest, pytest-asyncio, Vitest, httpx

---

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (includes Docker Compose)
- `make`
- Python 3.12+ and `pip` (for running unit tests locally)

---

## Running the Project

```bash
git clone https://github.com/arjunbojja1/telemetry-chaos-simulator.git
cd telemetry-chaos-simulator
make up
```

`make up` builds all six images from a shared repository context, starts the stack, and honors service health-check dependencies.

The first build takes ~3–5 minutes (downloading base images, installing dependencies). Subsequent runs use Docker layer cache and start in seconds.

**Open the dashboard:** http://localhost:3000

---

## Using the Dashboard

### Inject a fault

1. In **Chaos Control Center** (top-left), pick a target service and fault type
2. Choose an automatic clear duration and click **Inject Fault →**. The orchestrator pushes the config every second and clears it when the scenario expires.
3. Click **Start Load** to generate traffic (default 10 RPS)

### Fault types

| Fault | Behavior |
|---|---|
| **Latency Spike** | Adds a random sleep (configurable ms range) before processing each request |
| **Network Drop** | Returns HTTP 503 with configurable probability (1.0 = always drop) |
| **Schema Corruption** | Nulls specified fields in the request body before passing downstream |

### Reading the dashboard

- **Diagnostic Timeline** — one card per `correlation_id` (request trace). Shows which hops succeeded/failed, detected anomalies with severity badges, and MTTD (mean time to detect)
- **Service Health Grid** — live error rate and average latency per service, color-coded green/yellow/red
- **Log Stream** — raw event feed with `⚡` markers for fault events

### Stop all faults

Delete scenarios from the **Active Scenarios** list — the orchestrator immediately sends a disabled config to the target service.

---

## Anomaly Detection Rules

The telemetry engine evaluates four rules on every ingested packet:

| Rule | Trigger | Severity |
|---|---|---|
| `CASCADE_FAILURE_PROPAGATION` | Two consecutive hops both error within 500ms | critical |
| `LATENCY_SPIKE_DETECTED` | Any single hop latency > 2000ms, or total chain span > 3000ms | high / critical |
| `SCHEMA_CORRUPTION_TRAIL` | Corruption propagates to multiple hops or produces a downstream error | high |
| `SUSTAINED_ERROR_RATE` | Error rate > 30% on any service over the last 60s (evaluated every 10 packets) | medium / high |

MTTD is measured from the timestamp of the first `fault_applied` log packet to the timestamp of the first anomaly detection for that correlation ID.

---

## Log Packet Schema

Every service emits structured `LogPacket` events to `/ingest`. The canonical schema (defined in `services/shared/log_schema.py`):

```python
class LogPacket(BaseModel):
    packet_id: str            # UUID v4
    correlation_id: str       # Propagated via X-Correlation-ID header
    service: Literal["order", "inventory", "payment"]
    trace_hop: int            # 1=order, 2=inventory, 3=payment
    timestamp_utc: str        # ISO-8601 UTC
    timestamp_epoch: float    # Unix epoch (microsecond precision)
    level: Literal["INFO", "WARNING", "ERROR"]
    event_type: Literal["request_received", "downstream_call",
                         "response_sent", "fault_applied", "anomaly_detected"]
    http_method: str
    http_path: str
    http_status: Optional[int]
    latency_ms: Optional[float]
    downstream_url: Optional[str]
    downstream_status: Optional[int]
    fault_type: Optional[Literal["latency_spike", "schema_corruption", "network_drop"]]
    fault_detail: Optional[dict]
    payload_hash: Optional[str]   # SHA-256 of request body pre-mutation
    error_message: Optional[str]
    metadata: dict
```

---

## API Reference

### Order Service (8001)
| Method | Path | Description |
|---|---|---|
| `POST` | `/orders` | Submit an order `{"item_id": str, "quantity": int}` |
| `GET` | `/health` | Health check |
| `GET/POST` | `/admin/chaos` | Read or set active fault config; requires `X-Chaos-Token` |

### Inventory Service (8002)
| Method | Path | Description |
|---|---|---|
| `POST` | `/reserve` | Reserve stock (called by order service) |
| `GET` | `/health` | Health check |
| `GET/POST` | `/admin/chaos` | Read or set active fault config; requires `X-Chaos-Token` |

### Payment Service (8003)
| Method | Path | Description |
|---|---|---|
| `POST` | `/charge` | Process payment (called by inventory service) |
| `GET` | `/health` | Health check |
| `GET/POST` | `/admin/chaos` | Read or set active fault config; requires `X-Chaos-Token` |

### Chaos Orchestrator (8004)
| Method | Path | Description |
|---|---|---|
| `POST` | `/scenarios` | Create a fault scenario |
| `GET` | `/scenarios` | List active scenarios |
| `DELETE` | `/scenarios/{id}` | Delete scenario and clear fault on target service |
| `POST` | `/load/start` | Start load generator `{"rps": int}` |
| `POST` | `/load/stop` | Stop load generator |
| `GET` | `/health` | Health check |

### Telemetry Engine (8005)
| Method | Path | Description |
|---|---|---|
| `POST` | `/ingest` | Ingest a `LogPacket` (202 Accepted, queued async) |
| `WS` | `/ws` | WebSocket — streams `{type, packet, anomalies, mttd_ms}` |
| `GET` | `/metrics` | Queue depth, rejected packets, connected WebSocket clients |
| `GET` | `/health` | Health check |

---

## Testing

### Unit tests (no Docker required)

```bash
pip install fastapi httpx starlette pydantic pytest pytest-asyncio
pytest tests/unit/ -v
```

48 tests covering: schema validation, correlation and chaos middleware, protected control-plane access, scenario safety constraints, anomaly rules, MTTD tracking, queue processing, state bounds, and anomaly deduplication. CI requires at least 70% backend coverage; the current suite measures 77%.

### Integration tests (requires running stack)

```bash
make up   # in one terminal
pytest tests/integration/ -v
```

8 tests covering: the full order→inventory→payment chain, correlation propagation, latency and network faults, downstream status propagation, and telemetry ingestion.

### Frontend tests

```bash
cd frontend
npm test
```

GitHub Actions runs backend tests with coverage, frontend tests and production build, then the full Docker integration suite.

---

## Benchmarking

With the stack running, collect reproducible throughput and latency measurements:

```bash
python scripts/benchmark.py --requests 500 --concurrency 25
```

The script reports throughput, HTTP status counts, and mean/p50/p95/p99 latency.

### Reference local run

Measured on July 12, 2026 using five local single-worker uvicorn processes:

| Workload | Throughput | Mean | p95 | p99 | Errors |
|---|---:|---:|---:|---:|---:|
| 200 requests, concurrency 20 | 189.72 RPS | 100.53 ms | 153.80 ms | 196.15 ms | 0 |

For a controlled 2100 ms latency injection, the telemetry engine reported `LATENCY_SPIKE_DETECTED` with **2113.53 ms MTTD**:

```bash
python scripts/measure_mttd.py
```

These are development-machine reference measurements, not production capacity claims.

---

## Safety and Operational Boundaries

- One active scenario is allowed per target service to prevent competing fault configurations.
- Scenarios expire automatically after 5–3600 seconds.
- Health and chaos administration endpoints bypass data-plane faults, so injected network drops cannot lock out cleanup.
- Internal chaos administration endpoints require a shared `X-Chaos-Token`.
- Load generation is constrained to 1–100 RPS.
- Telemetry queues, global packet history, and per-correlation packet history are bounded.
- Service state is intentionally in-memory; restarting a container resets scenarios and telemetry history.

---

## Stopping

```bash
make down
```

---

## Project Structure

```
telemetry-chaos-simulator/
├── Makefile
├── .github/workflows/ci.yml
├── docker-compose.yml
├── scripts/benchmark.py
├── services/
│   ├── shared/               # Shared Pydantic schema + correlation middleware
│   │   ├── log_schema.py
│   │   └── correlation.py
│   ├── order/app/            # FastAPI service: POST /orders
│   ├── inventory/app/        # FastAPI service: POST /reserve
│   ├── payment/app/          # FastAPI service: POST /charge
│   ├── chaos_orchestrator/app/  # Scenario store + 1s push engine + load gen
│   └── telemetry/app/        # asyncio.Queue + anomaly detector + WS broadcaster
├── frontend/src/
│   ├── context/TelemetryContext.jsx  # WebSocket state + incident map + service stats
│   ├── components/
│   │   ├── ChaosControlCenter/       # Fault injection UI
│   │   ├── DiagnosticTimeline/       # Per-trace incident cards with anomaly badges
│   │   ├── ServiceHealthGrid.jsx     # Error rate + latency per service
│   │   └── LogStream.jsx             # Live event feed
│   └── utils/correlationMapper.js    # Groups WS messages by correlation_id
└── tests/
    ├── unit/                 # 48 unit tests (no Docker)
    └── integration/          # 8 integration tests (requires stack)
```
