# SupportLens

SupportLens is a chatbot observability platform with:
- `frontend`: React + Vite + TypeScript dashboard (production build served by Nginx)
- `backend`: FastAPI API with Postgres persistence and LLM integration

## Quick Start

```bash
cp .env.example .env
# optionally set OPENAI_API_KEY in .env
docker compose up --build
```

Open:
- Frontend: http://localhost:5173
- Backend docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

## Environment Variables

Root `.env` (used by docker compose):

```env
OPENAI_API_KEY=
LLM_MODEL=gpt-4o-mini
VITE_API_URL=http://localhost:8000
```

Behavior without API key:
- App still starts.
- Chat uses fallback response mode.
- Classification falls back to `General Inquiry`.
- Health endpoint reports `degraded` (not `unhealthy`).

## API Endpoints

- `POST /chat`: generate chatbot response + classify + persist trace
- `POST /traces`: classify provided trace + persist
- `GET /traces?category=<Category>`: list traces, most recent first
- `GET /analytics`: totals, category breakdown, average response time
- `GET /health`: dependency-aware health report

## Health Semantics

`GET /health` probes runtime dependencies and returns:
- app status: `healthy`, `degraded`, or `unhealthy`
- process uptime in seconds
- dependency details for database and LLM provider

Rules:
- Database unreachable => `unhealthy` + HTTP 503
- LLM key missing or provider unreachable with DB up => `degraded` + HTTP 200
- All dependencies operational => `healthy` + HTTP 200

## Logging

Backend emits structured JSON logs to stdout:
- per-request logs include method, path, status, duration, request ID
- request ID is returned via `x-request-id`
- classification anomalies and LLM failures are logged with context
- successful `/health` polls are intentionally not logged to reduce noise

## CI Pipeline

GitHub Actions workflow (`.github/workflows/ci.yml`) runs on push and PR:
1. `quality`: backend compile checks + frontend production build
2. `docker_build`: verifies Docker images build successfully
3. `e2e`: starts stack with `docker compose` (no API key) and runs `scripts/e2e.py`

The e2e script validates data flow, not just status codes:
- seeded data exists
- creating a trace increments analytics totals
- category filter only returns matching traces
- chat endpoint returns a persisted trace

## Notes on Seed Data

Seed traces are inserted only when the traces table is empty.
This prevents duplication on repeated `docker compose up` runs.

## Project Structure

```text
.
├── .github/workflows/ci.yml
├── backend
│   ├── app
│   │   ├── logging_config.py
│   │   ├── main.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   └── services
│   ├── Dockerfile
│   └── requirements.txt
├── frontend
│   ├── src
│   ├── Dockerfile
│   └── nginx.conf
├── scripts
│   └── e2e.py
└── docker-compose.yml
```
