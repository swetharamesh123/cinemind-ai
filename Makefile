.PHONY: setup api web test evals build
setup:
	python3 -m venv .venv
	.venv/bin/pip install -r services/cine-api/requirements-dev.txt
	cd apps/web && npm install
api:
	cd services/cine-api && ../../.venv/bin/python -m uvicorn app.main:app --reload --port 8000
web:
	cd apps/web && npm run dev
test:
	cd services/cine-api && ../../.venv/bin/python -m pytest tests -q
	cd apps/web && npm run lint && npm run typecheck && npm test
evals:
	cd services/cine-api && ../../.venv/bin/python -m app.evals_cli --min-pass-rate 0.85
build:
	cd apps/web && npm run build
