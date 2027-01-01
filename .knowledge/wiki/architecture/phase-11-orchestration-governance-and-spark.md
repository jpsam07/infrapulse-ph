# Phase 11 orchestration, governance, IaC, and PySpark parity

> Sources: InfraPulse PH Phase 11 verification run, 2026-12-31
> Raw: [Phase 11 orchestration, governance, IaC, PySpark parity, and chaos verification receipt](../../raw/architecture/2026-12-31-phase11-orchestration-governance-and-spark.md), [Phase 11 FOSS dependency receipt](../../raw/architecture/phase11-foss-deps-receipt.json), [Tier 2 stack check receipt](../../raw/architecture/2027-01-01-tier-2-stack-check.md), [Isolated stack check and volume backup receipt](../../raw/architecture/2027-01-01-isolated-stack-check.md), [Production readiness audit receipt](../../raw/architecture/2027-01-01-production-readiness-audit.md)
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

## Tier 2 stack check

Until 2027-01-01 nothing had started the whole stack. Marquez could not connect to its database, and the SeaweedFS health check always failed. CI now runs `tool/check_stack.sh`, which starts all nine services and uses each one. The check runs as its own Compose project with throwaway volumes and removes itself, so it cannot upgrade or write to a real stack. `make backup-volumes` archives the real volumes before an image upgrade. Superset still has no DuckDB driver, so it cannot read the warehouse.

## Gaps between running and used

Starting is not the same as being used. An audit on 2027-01-01 found that `SeaweedFS` and `OPA` have no caller in application code, no container receives `MLFLOW_TRACKING_URI`, and the container image lacks `contracts/`, which the warehouse build loads. Adding a driver would not fix Superset: the project writes DuckDB 2.0.1 files, and the driver for Superset 6.1.0 runs DuckDB 1.5.6. It can read the Parquet exports instead. Current gate status is in [DESIGN-TRADEOFFS.md](../../../docs/DESIGN-TRADEOFFS.md).

## See also

- [Accepted architecture decisions and layers](accepted-decisions-and-layers.md)
- [Phase 10 lakehouse core and financial integrity](../warehouse/phase-10-lakehouse-and-financial-integrity.md)
