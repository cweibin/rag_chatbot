.PHONY: help up down build logs clean dev prod test

# Default target
help:
	@echo "RAG Chatbot - Docker Commands"
	@echo "=============================="
	@echo "make up        - Start all services (development mode)"
	@echo "make down      - Stop all services"
	@echo "make build     - Build all containers"
	@echo "make logs      - View logs from all services"
	@echo "make logs-b    - View backend logs"
	@echo "make logs-f    - View frontend logs"
	@echo "make clean     - Remove containers, volumes, and images"
	@echo "make dev       - Start development environment with hot reload"
	@echo "make prod      - Start production environment"
	@echo "make test      - Run backend tests"
	@echo "make migrate   - Run database migrations"
	@echo "make shell-b   - Open shell in backend container"
	@echo "make shell-f   - Open shell in frontend container"
	@echo "make db-cli    - Open PostgreSQL CLI"
	@echo "make redis-cli - Open Redis CLI"

# Start all services (development mode with overrides)
up:
	docker-compose up -d

# Stop all services
down:
	docker-compose down

# Build all containers
build:
	docker-compose build

# View logs
logs:
	docker-compose logs -f

logs-b:
	docker-compose logs -f backend

logs-f:
	docker-compose logs -f frontend

# Clean up everything
clean:
	docker-compose down -v --rmi local
	docker system prune -f

# Development environment (with hot reload)
dev:
	docker-compose up

# Production environment (no overrides)
prod:
	docker-compose -f docker-compose.yml up -d --build

# Run tests
test:
	docker-compose exec backend pytest

# Database migrations
migrate:
	docker-compose exec backend alembic upgrade head

# Shell access
shell-b:
	docker-compose exec backend /bin/bash

shell-f:
	docker-compose exec frontend /bin/sh

# Database CLI
db-cli:
	docker-compose exec postgres psql -U ragchatbot -d rag_chatbot

# Redis CLI
redis-cli:
	docker-compose exec redis redis-cli

# MinIO CLI
minio-cli:
	docker-compose exec minio /bin/bash
