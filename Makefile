.PHONY: up down build logs migrate test lint format typecheck shell

up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f

migrate:
	cd backend && alembic upgrade head

test:
	cd backend && python -m pytest --cov=src --cov-report=term-missing -v

lint:
	cd backend && ruff check src tests && ruff format --check src tests

format:
	cd backend && ruff check --fix src tests && ruff format src tests

typecheck:
	cd backend && mypy src

shell:
	docker compose exec api bash
