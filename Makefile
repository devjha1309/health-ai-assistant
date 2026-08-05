.PHONY: up down build migrate ingest test lint logs seed dev shell-api shell-web

COMPOSE ?= docker compose
COMPOSE_FILES ?= -f docker-compose.yml
DEV_FILES ?= -f docker-compose.dev.yml

up:
	$(COMPOSE) $(COMPOSE_FILES) up -d

down:
	$(COMPOSE) $(COMPOSE_FILES) down

dev:
	$(COMPOSE) $(COMPOSE_FILES) $(DEV_FILES) up --build

build:
	$(COMPOSE) $(COMPOSE_FILES) build

migrate:
	$(COMPOSE) $(COMPOSE_FILES) exec api alembic upgrade head

ingest:
	./scripts/ingest_knowledge.sh

test:
	cd apps/api && pip install -e ".[dev]" && pytest
	cd apps/web && npm install && npm test

lint:
	cd apps/api && pip install -e ".[dev]" && ruff check src tests
	cd apps/web && npm install && npm run lint

logs:
	$(COMPOSE) $(COMPOSE_FILES) logs -f --tail=200

seed:
	./scripts/seed_demo_user.sh

wait:
	./scripts/wait_for_services.sh

shell-api:
	$(COMPOSE) $(COMPOSE_FILES) exec api bash

shell-web:
	$(COMPOSE) $(COMPOSE_FILES) exec web sh
