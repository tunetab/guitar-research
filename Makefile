UV ?= $(if $(wildcard .venv/bin/uv),.venv/bin/uv,uv)
export UV_NO_CACHE ?= 1

.PHONY: setup research-setup backend web test lint
setup:
	$(UV) sync --project backend
	cd web && npm install

research-setup:
	$(UV) sync --project backend --group research

backend:
	$(UV) run --no-sync --project backend uvicorn guitar_lab.main:app --host 127.0.0.1 --port 8000 --reload

web:
	cd web && npm run dev -- --host 127.0.0.1

test:
	$(UV) run --no-sync --project backend pytest

lint:
	$(UV) run --no-sync --project backend ruff check backend
	cd web && npm run lint
