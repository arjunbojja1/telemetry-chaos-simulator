.PHONY: prepare build up down

prepare:
	for svc in order inventory payment chaos_orchestrator telemetry; do \
		cp -r services/shared services/$$svc/shared; \
	done

build: prepare
	docker compose build

up: build
	docker compose up

down:
	docker compose down
