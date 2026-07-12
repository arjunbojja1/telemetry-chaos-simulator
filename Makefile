.PHONY: build up down test test-unit test-coverage test-integration frontend-build

build:
	docker compose build

up: build
	docker compose up

down:
	docker compose down

test: test-unit frontend-build

test-unit:
	pytest tests/unit/ -q

test-coverage:
	pytest tests/unit/ -q --cov=services --cov-report=term-missing --cov-fail-under=70

test-integration:
	pytest tests/integration/ -q

frontend-build:
	cd frontend && npm run build
