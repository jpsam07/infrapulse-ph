.PHONY: help verify lakehouse-up lakehouse-down governance-up spark-test

help:
	@echo "InfraPulse PH targets:"
	@echo "  make verify         Run Tier 1 offline lint, tests, doc gates, and OpenSpec checks"
	@echo "  make lakehouse-up   Start Tier 2 --profile lakehouse services (Docker Compose)"
	@echo "  make lakehouse-down Stop Tier 2 Docker Compose services"
	@echo "  make governance-up  Start Tier 2 --profile lakehouse and --profile governance services"
	@echo "  make spark-test     Run bounded local PySpark batch and streaming parity tests"

verify:
	uv run ruff check .
	uv run pytest -v
	bash tool/check_docs.sh
	bash tool/check_promotion_policy.sh
	openspec validate --all --strict

lakehouse-up:
	docker compose --profile lakehouse up -d

lakehouse-down:
	docker compose --profile lakehouse --profile governance down

governance-up:
	docker compose --profile lakehouse --profile governance up -d

spark-test:
	uv run pytest -m spark -v
