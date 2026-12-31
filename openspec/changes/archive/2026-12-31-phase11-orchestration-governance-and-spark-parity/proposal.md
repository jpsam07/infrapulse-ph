## Why

Phase 10 delivered exact `DECIMAL(18, 2)` financial integrity, ODCS YAML contracts, `dlt` incremental ingestion, zero-JVM Delta Lake + Iceberg metadata, AWAP swaps, and real-data SCD2/cumulative marts in Tier 1. However, InfraPulse PH still lacks asset-aware orchestration with partition backfills, a config-driven medallion ETL template with PySpark batch/streaming parity, runtime OpenLineage events, executable OPA access policies, API telemetry, Infrastructure as Code for object storage, composable Tier 2 Docker Compose profiles, and automated chaos recovery tests.

Phase 11 delivers `CAP-13` and `CAP-14` per [ADR-0010](../../../../docs/adr/0010-dagster-tier2-orchestration-and-pyspark-parity.md) and [ADR-0012](../../../../docs/adr/0012-openlineage-odcs-unity-catalog-opa-and-opentofu-governance.md) while keeping Tier 1 offline, zero-JVM, and under 15 seconds in CI.

## What Changes

- Add Dagster software-defined assets under `orchestration/dagster/` wrapping `dlt` ingestion, AWAP warehouse builds, `dbt-duckdb` models, Delta/XTable exports, and `infra_year` partition backfills.
- Add a config-driven reusable medallion ETL template runner under `src/infrapulse/templates/` (DuckDB default engine) and a bounded local PySpark parity runner (`src/infrapulse/spark_runner.py`, `tests/test_spark_parity.py`) covering batch `MERGE INTO` and micro-batch Structured Streaming (`foreachBatch` + checkpointing) behind `pytest -m spark`.
- Add a runtime OpenLineage emitter (`src/infrapulse/openlineage_emitter.py`) producing `START`, `COMPLETE`, and `FAIL` JSON events with schema and column-lineage facets (offline JSONL in Tier 1, optional Marquez HTTP transport in Tier 2).
- Add OPA Rego RBAC and column-masking policies (`policies/opa/lakehouse_access.rego` and unit tests) and OpenTofu HCL (`infra/opentofu/`) declaring SeaweedFS buckets and least-privilege policies.
- Instrument `src/infrapulse/api.py` with OpenTelemetry tracing spans and Prometheus `/metrics`.
- Upgrade `docker-compose.yml` into composable `--profile lakehouse` (`SeaweedFS`, `PostgreSQL + pgvector`, `Dagster`, `FastAPI`, `MLflow OSS`) and `--profile governance` (`Unity Catalog OSS`, `Marquez`, `OPA`, `Prometheus`) services, and add a non-blocking `spark-parity` job to `.github/workflows/ci.yml`.
- Add an automated chaos and failure-injection recovery test suite (`tests/test_chaos_recovery.py`).

## Capabilities

### New Capabilities
- `orchestration-templates-and-spark-parity`: Tier 2 Dagster software-defined assets with `infra_year` partition backfills, config-driven reusable medallion ETL templates, and bounded local PySpark batch `MERGE INTO` plus Structured Streaming `foreachBatch` parity (`CAP-13`).
- `governance-observability-iac-and-chaos`: Runtime OpenLineage event emission, OPA Rego policy-as-code tests, OpenTelemetry spans and Prometheus `/metrics`, OpenTofu HCL for SeaweedFS, composable Tier 2 Docker Compose lakehouse/governance profiles, and automated chaos recovery tests (`CAP-14`).

### Modified Capabilities
<!-- No existing archived spec requirements are weakened or removed. -->

## Impact

- **Python modules:** New `orchestration/dagster/`, `src/infrapulse/templates/`, `src/infrapulse/spark_runner.py`, and `src/infrapulse/openlineage_emitter.py`; updates to `src/infrapulse/api.py`, `src/infrapulse/warehouse.py`, and `src/infrapulse/cli.py`.
- **Governance, IaC, and infra:** New `policies/opa/`, `infra/opentofu/`, updated `docker-compose.yml`, and updated `.github/workflows/ci.yml`.
- **Dependencies:** Adds OSI-approved FOSS packages (exact versions verified before install): `prometheus-client` and `opentelemetry-api`/`opentelemetry-sdk` in core or observability group, plus optional `spark` (`pyspark`) and `orchestration` (`dagster`) dependency groups so default Tier 1 `uv sync` stays lean and zero-JVM.
- **Tier boundary and non-goals:** Default Tier 1 `uv run pytest -v` excludes `-m spark` and runs 100% offline without Docker or JVM. SQLAlchemy/Alembic `ReviewStore`, `PostgreSQL + pgvector` Hybrid Semantic Search, and `MLflow` feature store ship in Phase 12 (`CAP-15`).
