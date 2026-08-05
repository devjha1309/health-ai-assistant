# VitaCoach Health AI Assistant

VitaCoach is a production-oriented monorepo for an AI-powered health coaching platform. It combines a FastAPI backend, Next.js web app, Celery workers, PostgreSQL, Redis, and Qdrant vector search — orchestrated with Docker Compose locally and Kubernetes in production.

## Features

- AI coach chat (streaming) with optional meal image analysis
- Meal logging: manual, barcode, voice, and image recognition
- Goals, water/steps/weight tracking, workouts, diet plans, health reports
- JWT auth + optional Google OAuth hooks
- WCAG 2.2-oriented web UI (skip link, focus, contrast, responsive type)

## Architecture

| Service    | Host port (local compose) | Description |
|------------|---------------------------|-------------|
| Web        | 3010 (or 3000)            | Next.js frontend |
| API        | 8000                      | FastAPI backend |
| PostgreSQL | 5433 → 5432               | Primary database |
| Redis      | 6380 → 6379               | Cache + Celery broker |
| Qdrant     | 6333                      | Vector store for RAG |

**LLM (default in this repo):** Groq OpenAI-compatible API (`llama-3.3-70b-versatile`)  
**Vision:** Groq vision model (`qwen/qwen3.6-27b`)  
**Embeddings:** `text-embedding-3-large` (requires OpenAI-compatible embeddings when RAG ingest is used)

```
┌─────────┐     ┌─────────┐     ┌──────────┐
│   Web   │────▶│   API   │────▶│ Postgres │
│  :3010  │     │  :8000  │     └──────────┘
└─────────┘     │         │     ┌──────────┐
                │         │────▶│  Redis   │
                │         │     └──────────┘
                │         │     ┌──────────┐
                └─────────┼────▶│  Qdrant  │
                          │     └──────────┘
                ┌─────────┴─────────┐
                │ Worker │   Beat   │
                └──────────────────┘
```

The web app calls the API through a same-origin Next.js rewrite (`/api/proxy/*`) to avoid CORS issues between `localhost` and `127.0.0.1`.

## Repository layout

```
health-ai-assistant/
├── apps/
│   ├── api/          # FastAPI backend (Python 3.11)
│   └── web/          # Next.js frontend
├── knowledge/        # RAG source documents (mounted into API)
├── docs/             # Extra docs (Git workflow, etc.)
├── infra/
│   ├── docker/       # Dockerfiles and Postgres init
│   └── k8s/          # Kubernetes manifests (Kustomize)
├── scripts/          # Helper scripts (ingest, seed, probe)
├── .github/workflows/# CI, CD, and knowledge ingest workflows
├── docker-compose.yml
└── Makefile
```

## Prerequisites

- Docker Desktop 4.x+ (or Docker Engine + Compose v2)
- Python 3.11+ (for local API development without Docker)
- Node.js 22+ (for local web development)
- `make` (optional, recommended)
- `gh` (optional, for GitHub PRs)

## Quick start (Docker)

1. **Clone and configure environment**

   ```bash
   git clone <repo-url> health-ai-assistant
   cd health-ai-assistant
   cp .env.example .env
   ```

   Edit `.env` and set at minimum:
   - `GROQ_API_KEY` (chat/vision) **or** `OPENAI_API_KEY`
   - `JWT_SECRET_KEY`, `JWT_REFRESH_SECRET_KEY`
   - `ALLOWED_ORIGINS` including both `http://localhost:3010` and `http://127.0.0.1:3010`

2. **Start core services**

   ```bash
   make up
   # or
   docker compose up -d
   ```

3. **Run database migrations**

   ```bash
   make migrate
   ```

4. **Seed a demo user**

   ```bash
   make seed
   ```

5. **(Optional) Ingest the knowledge base**

   Requires a working embeddings provider:

   ```bash
   make ingest
   ```

6. **Open the apps**

   - Web: http://127.0.0.1:3010 (or the mapped web port)
   - API docs: http://127.0.0.1:8000/docs
   - Health: http://127.0.0.1:8000/health

### Demo login

- Email: `demo@vitacoach.app`
- Password: `VitaCoachDemo123!`

## Local web (recommended while iterating on UI)

With API containers running:

```bash
cd apps/web
npm install
npx next dev --port 3010 --hostname 127.0.0.1
```

The browser uses `/api/proxy` → `http://localhost:8000/api/v1`.

## Development mode (full stack hot reload)

```bash
make dev
# equivalent to:
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
```

## Makefile targets

| Target | Description |
|--------|-------------|
| `make up` | Start production-like Docker stack |
| `make dev` | Start stack with hot reload |
| `make down` | Stop and remove containers |
| `make build` | Build all Docker images |
| `make migrate` | Run Alembic migrations in API container |
| `make ingest` | Ingest `knowledge/` into vector store |
| `make seed` | Create demo VitaCoach user |
| `make test` | Run API (pytest) and web (vitest) tests |
| `make lint` | Run ruff + ESLint |
| `make logs` | Tail container logs |

## Git & contributing

See **[docs/GIT.md](docs/GIT.md)** for:

- first-time publish to GitHub
- feature-branch + PR workflow
- what not to commit

## Testing

```bash
make test

# API only
cd apps/api && pip install -e ".[dev]" && pytest -v

# Web only
cd apps/web && npm install && npm test && npm run lint && npm run build
```

## Environment variables

See `.env.example` for the full list. Important variables:

| Variable | Description |
|----------|-------------|
| `GROQ_API_KEY` | Groq API key for chat/vision |
| `LLM_BASE_URL` | OpenAI-compatible base URL (Groq default supported) |
| `LLM_MODEL` | Chat model id |
| `VISION_MODEL` | Vision model id |
| `OPENAI_API_KEY` | Optional; needed for embeddings/RAG ingest |
| `ALLOWED_ORIGINS` | Comma-separated browser origins |
| `JWT_SECRET_KEY` | Access token signing key |
| `NEXT_PUBLIC_API_URL` | Absolute API URL used by Next rewrites |

## Accessibility

Web UI work follows WCAG 2.2 Level AA guidance in `.cursor/rules/wcag-2-2.mdc` (skip link, focus rings, form labeling, dialog focus, responsive type scale without shrinking body below 16px).

## License

Proprietary — All rights reserved.
