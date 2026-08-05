# Health AI Assistant API

Production FastAPI backend for the AI Health Assistant platform.

## Features

- JWT + Google OAuth authentication
- Meal logging with barcode lookup and voice input
- Water, steps, and weight tracking
- Workout recommendations and logging
- Goal management
- AI coach chat (streaming SSE)
- Personalized diet plans
- Health reports and dashboards
- RAG document ingestion and search
- Subscription management
- Push notifications via Celery workers

## Quick Start

```bash
cp .env.example .env
pip install -e ".[dev]"
alembic upgrade head
uvicorn src.main:app --reload
```

API docs: http://localhost:8000/docs

## Architecture

Clean architecture with domain, application, infrastructure, and presentation layers.
Dependency injection via `dependency-injector`. Async SQLAlchemy + asyncpg for PostgreSQL.
