# 0002: Use Pydantic v2 contracts, DuckDB SQL assertions, partitioned Parquet exports, and DQ SLA gates

Downstream analytics, AI evaluation, and the static web app depend on stable column types, non-corrupted metrics, and verifiable pipeline runs.

We will enforce declarative data contracts using Pydantic v2 models for raw manifests and row schemas paired with DuckDB SQL assertions for warehouse-level invariants. Each build will record run metadata in `meta_pipeline_runs` and `meta_dq_runs`, enforce explicit SLA gates, and export partitioned Parquet and CSV artifacts under `data/exports/{bronze,silver,gold}/` (partitioned by `infra_year` and `region_key` where applicable).

## SLA gate thresholds

- **Fail (blocking):** Zero rows promoted to `silver_flood_projects`, or blocking quarantine rate exceeds 5.0% of Bronze rows.
- **Warn (non-blocking):** `psgc_region_province_mismatch` rate exceeds 2.0%, or `cost_exceeds_abc` rate exceeds 10.0%.

## Considered options

- **Pandera DataFrame schemas:** Expressive DataFrame validation, but requires pulling in `pandas` or `polars` plus `pandera` solely to mirror checks that Pydantic v2 and DuckDB SQL already express natively at zero extra memory copy cost.

## Consequences

- `src/infrapulse/contracts.py` becomes the single Python source of truth for schema and SLA definitions.
- Every pipeline run leaves an auditable row in `meta_pipeline_runs` and `meta_dq_runs`, powering the Phase 4 API and Phase 5 Data Quality Monitor.
- Column-level lineage is emitted as a versioned JSON manifest alongside BI exports.
