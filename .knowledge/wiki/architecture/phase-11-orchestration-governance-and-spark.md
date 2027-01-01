# Phase 11 orchestration, governance, IaC, and PySpark parity

> Sources: InfraPulse PH Phase 11 verification run, 2026-12-31
> Raw: [Phase 11 orchestration, governance, IaC, PySpark parity, and chaos verification receipt](../../raw/architecture/2026-12-31-phase11-orchestration-governance-and-spark.md), [Phase 11 FOSS dependency receipt](../../raw/architecture/phase11-foss-deps-receipt.json), [Tier 2 stack check receipt](../../raw/architecture/2027-01-01-tier-2-stack-check.md), [Isolated stack check and volume backup receipt](../../raw/architecture/2027-01-01-isolated-stack-check.md), [Production readiness audit receipt](../../raw/architecture/2027-01-01-production-readiness-audit.md), [Tier 2 wiring receipt](../../raw/architecture/2027-01-01-tier-2-wiring.md), [Automated public refresh receipt](../../raw/architecture/2027-01-01-automated-public-refresh.md), [Dagster weekly refresh receipt](../../raw/architecture/2027-01-01-dagster-weekly-refresh.md), [Contract status in the containers receipt](../../raw/architecture/2027-01-01-contract-status-containers.md), [Unfinished contracts release receipt](../../raw/architecture/2027-01-01-unfinished-contracts-release.md)
> Updated: 2027-01-01

## Overview

Phase 11 delivers `CAP-13` and `CAP-14` (`ADR-0010`, `ADR-0012`), adding Tier 2 Dagster software-defined assets, config-driven reusable medallion ETL templates, bounded local PySpark batch and Structured Streaming parity, runtime OpenLineage v2 events, OPA Rego RBAC/masking policies, OpenTofu HCL for SeaweedFS, FastAPI OpenTelemetry and Prometheus telemetry, composable Docker Compose profiles, and automated chaos recovery tests while keeping default Tier 1 CI zero-JVM.

## Orchestration, templates, and PySpark parity (CAP-13)

- **Dagster software-defined assets:** `orchestration/dagster/` defines five medallion assets (`raw_bettergov_dlt`, `duckdb_awap_warehouse`, `dbt_medallion_models`, `lakehouse_delta_iceberg`, and `infra_year_partition_slice`) with static `2018` to `2025` `infra_year` partitions and an `infra_year_backfill_job`.
- **Config-driven medallion ETL template:** `src/infrapulse/templates/` validates `contracts/pipelines/flood_control_medallion.yaml` via Pydantic v2 `MedallionPipelineSpec` and executes ODCS validation, AWAP DuckDB builds, Delta/Iceberg exports, and OpenLineage emission idempotently via `infrapulse run-template`.
- **Bounded PySpark parity:** `src/infrapulse/spark_runner.py` and `tests/test_spark_parity.py` implement `local[2]` batch upsert parity (`DecimalType(18,2)`) and micro-batch Structured Streaming (`foreachBatch` + durable checkpointing) behind `@pytest.mark.spark`. Default `uv run pytest -v` deselects Spark tests (`35 passed, 2 deselected` in `10.43s`), while `.github/workflows/ci.yml` runs a non-blocking `spark-parity` job on Java 17.

## Governance, observability, IaC, and chaos recovery (CAP-14)

- **Runtime OpenLineage v2:** `src/infrapulse/openlineage_emitter.py` emits `START`, `COMPLETE`, and `FAIL` JSONL events carrying `schema`, `columnLineage` (from `src/infrapulse/lineage.py`), and `errorMessage` facets, with best-effort Marquez HTTP delivery when `OPENLINEAGE_URL` is configured.
- **OPA Rego and OpenTofu HCL:** `policies/opa/lakehouse_access.rego` and unit tests enforce default-deny RBAC and column masking across `public_viewer`, `auditor`, and `platform_admin`. `infra/opentofu/` declares `bronze`, `silver`, `gold`, `quarantine`, and `lakehouse` SeaweedFS buckets with versioning, lifecycle expiration, and least-privilege policies using `TF_VAR_*` inputs.
- **API telemetry and Docker Compose:** `src/infrapulse/api.py` wraps requests in OpenTelemetry spans (`opentelemetry-api==1.46.2`, `opentelemetry-sdk==1.46.2`) and serves isolated-registry Prometheus `/metrics` (`prometheus-client==0.27.0`). `docker-compose.yml` splits opt-in Tier 2 services into `--profile lakehouse` (`seaweedfs`, `postgres` with `pgvector:pg17`, `api`, `dagster`, `mlflow`) and `--profile governance` (`unity-catalog`, `marquez`, `opa`, `prometheus`), verified via `docker compose --profile lakehouse --profile governance config`. `ADR-0013` later replaced the second profile with `--profile observability` (`marquez`, `opa`, `prometheus`) and removed `unity-catalog`.
- **Chaos recovery:** `tests/test_chaos_recovery.py` verifies AWAP rollback on injected audit failure (with OpenLineage `FAIL` event), poison-pill quarantine isolation with `0.00` PHP drift, and idempotent retry recovery after a simulated Bronze crash.

## Automated refresh

`.github/workflows/deploy-pages.yml` refreshes the live site each week. Run by hand on `main`, it found no change and reused the site. Its Monday timer has not been checked yet.

- **Compare first:** `infrapulse fetch` compares the sources and the code commit with the live site. A push always builds.
- **Reuse an unchanged site:** `tool/reuse_site.sh` takes the last `github-pages` artifact, if its run record matches the live one, and replaces only that record. Otherwise the workflow does a full build. Artifacts must be kept for 90 days explicitly, because they expired 1 day after they were made.
- **Stop on large changes:** A person accepts one exact file by starting the workflow with its SHA-256.
- **One issue for each outage:** `tool/report_refresh.sh` opens, updates, or closes an issue labeled `data-refresh`. Only that job may write issues.
- **Self-hosted option:** `weekly_refresh_job` in Dagster uses the same download code and skips the pipeline when nothing changed. Its schedule is off unless `INFRAPULSE_REFRESH_SCHEDULE=on` in `.env`. The setting survives a new container, and a choice on the Dagster page does not.

## Current Tier 2 state

`ADR-0019` removed SeaweedFS, OpenTofu, and OPA, so the sections above that describe them are history. The remaining services are all used by the application. `tool/check_stack.sh` proves it in CI: it runs `medallion_pipeline_job` twice in a throwaway Compose project, then finds the lineage in Marquez, the runs in MLflow, the totals in Superset, and a review in PostgreSQL.

- **Dagster needs 2 GB.** It uses 754 MB when idle and peaked at 1,365 MB on the full dataset. Under the old 768 MB limit the job was killed. Steps run in one process, because DuckDB allows one writer.
- **The status source fits.** On the real files, the pipeline with contracts in every status peaked at 641 MB, without the Dagster page.
- **Known gap in the logs:** Console lines stop when `bi_exports` starts, although the remaining steps run and succeed.
- **A healthy page is not a working service.** Dagster's `/server_info` answered while no asset had ever loaded.
- **Superset reads Parquet.** The project writes DuckDB 2.0.1 files, and the driver for Superset 6.1.0 runs DuckDB 1.5.6.
- **Alembic owns the PostgreSQL schema.** The API container migrates before it starts. SQLite in Tier 1 still creates its own tables, and a test keeps both in step.
- **Backups:** `make backup-volumes` archives the real volumes before an image upgrade.

## See also

- [Accepted architecture decisions and layers](accepted-decisions-and-layers.md)
- [Phase 10 lakehouse core and financial integrity](../warehouse/phase-10-lakehouse-and-financial-integrity.md)
