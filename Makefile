.PHONY: help verify full-refresh lakehouse-up lakehouse-down observability-up backup-volumes spark-test screenshots

help:
	@echo "InfraPulse PH targets:"
	@echo "  make verify            Run Tier 1 offline lint, tests, doc gates, and OpenSpec checks"
	@echo "  make full-refresh      Build warehouse, sync feedback, build dbt Gold marts, and export BI/JSON"
	@echo "  make lakehouse-up      Start Tier 2 --profile lakehouse services (Docker Compose)"
	@echo "  make lakehouse-down    Stop Tier 2 Docker Compose services"
	@echo "  make observability-up  Start Tier 2 --profile lakehouse and --profile observability services"
	@echo "  make backup-volumes    Stop Tier 2 services and archive their Docker volumes to backups/"
	@echo "  make spark-test        Run bounded local PySpark batch and streaming parity tests"
	@echo "  make screenshots       Run Playwright E2E and capture fresh Light/Dark screenshots"

verify:
	uv run ruff check .
	uv run mypy src
	uv run pytest -v
	bash tool/check_docs.sh
	bash tool/check_promotion_policy.sh
	@if command -v openspec >/dev/null 2>&1; then openspec validate --all --strict; else echo "openspec CLI not installed: skipping spec validation"; fi

full-refresh:
	uv run infrapulse build --enforce-sla
	uv run infrapulse sync-feedback
	uv run dbt build --project-dir dbt --profiles-dir dbt
	uv run infrapulse export-bi --require-dbt

lakehouse-up:
	bash tool/init_env.sh
	docker compose --profile lakehouse up -d --build

lakehouse-down:
	POSTGRES_PASSWORD=unused SUPERSET_SECRET_KEY=unused docker compose --profile lakehouse --profile observability down

observability-up:
	bash tool/init_env.sh
	docker compose --profile lakehouse --profile observability up -d --build

backup-volumes:
	bash tool/backup_volumes.sh

spark-test:
	uv run pytest -m spark -v

screenshots:
	cd web && npx playwright test
