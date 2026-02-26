# SupportLens Assessment

SupportLens is a lightweight observability platform for a customer support chatbot.

It includes:
- `frontend`: React + Vite + TypeScript single-page dashboard and chatbot UI
- `backend`: FastAPI service with Postgres persistence and LLM-powered classification

## Features Delivered

- Live chatbot experience (`POST /chat`) powered by an LLM
- Trace ingestion endpoint (`POST /traces`) that classifies each trace with a second LLM call
- Trace list endpoint (`GET /traces`) with category filtering
- Aggregate analytics endpoint (`GET /analytics`) with:
  - total traces
  - category breakdown (count + percentage)
  - average response time
- Pre-seeded dataset of 22 realistic traces spread across all 5 categories
- Polished dashboard UI with:
  - aggregate cards and percentage bars
  - category filter
  - color-coded category badges
  - expandable trace rows for full details
- Auto-refresh every 20 seconds

## Tech Stack

- Frontend: React 18, Vite, TypeScript
- Backend: FastAPI, SQLAlchemy, Pydantic
- Database: PostgreSQL 16
- LLM: OpenAI Chat Completions API (`gpt-4o-mini` by default)
- Local runtime: Docker Compose

## One-Command Local Run

Prerequisite: Docker + Docker Compose installed.

```bash
docker compose up --build
```

Then open:
- Frontend: http://localhost:5173
- Backend docs: http://localhost:8000/docs

## Environment Variables

Create a root `.env` (optional, for real LLM calls):

```env
OPENAI_API_KEY=your_key_here
LLM_MODEL=gpt-4o-mini
```

Notes:
- If `OPENAI_API_KEY` is missing, app still runs and seed data is available.
- In no-key mode, chatbot and classification use fallback behavior so the app remains demoable locally.
- For the assessment Loom, set `OPENAI_API_KEY` to demonstrate real live LLM calls.

## API Endpoints

- `POST /chat`
  - Request: `{ "user_message": "..." }`
  - Behavior: generates bot response (LLM), classifies trace (LLM), saves and returns full trace.

- `POST /traces`
  - Request: `{ "user_message": "...", "bot_response": "...", "response_time_ms": 123 }`
  - Behavior: classifies via LLM, saves, returns full trace.

- `GET /traces?category=<Category>`
  - Optional category values:
    - `Billing`
    - `Refund`
    - `Account Access`
    - `Cancellation`
    - `General Inquiry`

- `GET /analytics`
  - Returns totals, category breakdown, and average response time.

## Prompting Approach

### Chatbot system prompt
Instructs model to behave as a concise, professional SaaS billing support agent and avoid inventing policy details.

### Classification prompt
- Forces exactly one label from the allowed five categories.
- Uses user message as primary intent.
- Uses bot reply as supporting context.
- Includes tie-break order for multi-intent messages:
  `Cancellation > Refund > Account Access > Billing > General Inquiry`

## Project Structure

```text
.
├── backend
│   ├── app
│   │   ├── main.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── seed_data.py
│   │   └── services
│   │       ├── analytics.py
│   │       └── llm.py
│   ├── Dockerfile
│   └── requirements.txt
├── frontend
│   ├── src
│   │   ├── components
│   │   ├── lib
│   │   ├── App.tsx
│   │   └── styles.css
│   ├── Dockerfile
│   └── package.json
└── docker-compose.yml
```

## Sample PR Requirement

A sample PR template is included in `SAMPLE_PR.md`.
Suggested flow:
1. Push this project to `main`
2. Create feature branch (example: `feature/dashboard-search`)
3. Implement one meaningful improvement
4. Open PR using the template content

## Loom Checklist (3-5 min)

1. Run `docker compose up --build`
2. Open dashboard
3. Show seeded traces + analytics
4. Send a new chatbot message
5. Show new trace appears with category + response time
6. Briefly explain architecture and classification prompt strategy
