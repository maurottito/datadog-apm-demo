# Datadog APM Demo

A two-service Python/Flask application that demonstrates **Datadog APM** (Application Performance Monitoring) with distributed tracing, latency analysis, and error tracking — all running locally via Docker Compose.

## Architecture

```
[Browser / curl]
      |
  :5000  frontend (Flask)  ──── HTTP ────▶  :5001  backend (Flask)
      |                                              |
      └──────────────── traces ─────────────────────┘
                             |
                       Datadog Agent :8126
                             |
                       datadoghq.com (APM UI)
```

Both services are auto-instrumented using **`ddtrace-run`** — zero code changes required. The Datadog Agent collects spans from both services and stitches them into a single distributed trace.

## Prerequisites

| Tool | Version |
|---|---|
| Docker Desktop | 4.x or later |
| Docker Compose | v2 (bundled with Docker Desktop) |
| Datadog account | Free trial at https://www.datadoghq.com |

## Quick Start

### 1. Get your Datadog API key

Log in to Datadog → **Organization Settings** → **API Keys** → copy your key.  
Direct link: https://app.datadoghq.com/organization-settings/api-keys

### 2. Set up environment variables

```bash
cp env.example .env
# Open .env and replace "your_datadog_api_key_here" with your actual key
```

### 3. Build and run

```bash
docker compose up --build
```

Wait ~20 seconds for all three containers (agent, backend, frontend) to start.

### 4. Generate traffic

```bash
# List products (normal trace)
curl http://localhost:5000/products

# Fetch a single product
curl http://localhost:5000/products/1

# Trigger a slow request (~2 s delay) — shows latency in APM
curl http://localhost:5000/slow

# Trigger an error — shows error spans with stack traces in APM
curl http://localhost:5000/error
```

### 5. View traces in Datadog

- **APM → Traces**: https://app.datadoghq.com/apm/traces
- **APM → Service Map**: https://app.datadoghq.com/apm/map
- **APM → Services**: https://app.datadoghq.com/apm/services

Traces appear within ~30 seconds of the first request.

## Endpoints

| Service | Endpoint | Description |
|---|---|---|
| frontend | `GET /` | Welcome page, lists available routes |
| frontend | `GET /products` | Proxy → backend `/products` |
| frontend | `GET /products/<id>` | Proxy → backend `/products/<id>` |
| frontend | `GET /slow` | Simulates a slow DB query (~1.5–3 s) |
| frontend | `GET /error` | Triggers an intentional `500` error |
| backend | `GET /health` | Liveness probe |

## Stopping the demo

```bash
docker compose down
```

## Project Structure

```
datadog-apm-demo/
├── backend/
│   ├── app.py            # Flask API (products, slow, error endpoints)
│   ├── requirements.txt  # flask, requests, ddtrace
│   └── Dockerfile        # python:3.12-slim + ddtrace-run
├── frontend/
│   ├── app.py            # Flask gateway — proxies to backend
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml    # Agent + frontend + backend wired together
├── env.example           # Template — copy to .env and add your API key
├── README.md             # This file
└── CLASSROOM_GUIDE.md    # Step-by-step walkthrough for class
```

## How instrumentation works

1. **`ddtrace-run`** wraps the Python process and monkey-patches Flask and `requests` at startup.
2. Every incoming HTTP request to Flask becomes a **span** tagged with `service`, `env`, `version`.
3. When `frontend` calls `backend` via `requests.get(...)`, `ddtrace` automatically injects **distributed tracing headers** into the outbound request.
4. The backend reads those headers and continues the same trace, so both spans appear under one **trace ID** in the UI.
5. Both services send spans to the **Datadog Agent** container on `datadog-agent:8126`, which batches and forwards them to `datadoghq.com`.

