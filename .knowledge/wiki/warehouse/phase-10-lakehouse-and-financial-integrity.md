# Phase 10 lakehouse core and financial integrity

> Sources: InfraPulse PH Phase 10 verification run, 2026-12-31
> Raw: [Phase 10 lakehouse core and financial integrity verification receipt](../../raw/warehouse/2026-12-31-phase10-lakehouse-and-financial-integrity.md), [Phase 10 FOSS dependency receipt](../../raw/architecture/phase10-foss-deps-receipt.json)
> Updated: 2026-12-31

## Overview

Phase 10 hardened InfraPulse PH's Tier 1 core (`CAP-11` and `CAP-12`) from plain Parquet and binary floating-point `DOUBLE` totals into an ACID, centavo-exact lakehouse with versioned ODCS YAML contracts, `dlt` incremental state ingestion, zero-JVM Delta Lake (`delta-rs`) plus Iceberg metadata export, AWAP atomic Gold publishing, real-data SCD Type 2 history, and a sequential `2018` to `2025` cumulative contractor mart.

## Financial integrity and ODCS contract

- **ODCS YAML contract:** `contracts/bettergov_flood_control.odcs.yaml` (`infrapulse-bettergov-flood-control@1.0.0`) is the single source of required columns, `DECIMAL(18,2)` monetary types, and DQ SLA limits loaded by `src/infrapulse/contracts.py`.
- **Exact `DECIMAL(18,2)` reconciliation:** Across all `9,855` real DPWH flood-control contracts, `SUM(bronze_parseable_abc_php)` (`563,276,984,063.20` PHP) and `SUM(bronze_parseable_cost_php)` (`547,603,497,105.14` PHP) reconcile to `SUM(silver) + SUM(quarantine)` with exact `0.00` PHP drift.
- **AWAP staging swap:** Gold tables build in `gold_staging`, pass row-count and centavo conservation audits, and publish atomically. Any failed audit rolls back the transaction and preserves the prior valid Gold state.

## Delta Lake, Iceberg export, and dlt ingestion

- **Zero-JVM Delta Lake:** `src/infrapulse/lakehouse.py` writes all 7 Bronze, Silver, and Gold tables via `deltalake==1.7.0` (`Apache-2.0`) and `arro3-core==0.9.1` directly from DuckDB Arrow streams, preserving `decimal(18,2)` and supporting versioned time-travel reads.
- **Iceberg metadata export:** `export_iceberg_metadata()` writes Iceberg v2 metadata pointing directly to the active Delta Parquet files with `0` duplicated Parquet bytes (invoking the Apache XTable CLI when available).
- **Incremental `dlt` ingestion:** `src/infrapulse/ingest_dlt.py` (`dlt==1.34.0`, `Apache-2.0`) runs hermetic merge deduplication by `global_id`, bounded HTTP 429 exponential backoff, and JSONL dead-letter quarantine for malformed payloads.

## Real-data SCD2 and cumulative marts

- **`dim_project_status_scd2` and `dim_contractor_scd2`:** Driven by `silver_project_snapshots` (`ingestion_batch_ts` + SHA-256 `record_hash`), verified offline on a two-snapshot real-row revision fixture (correcting `24EE0036` from Isabela to Palawan) with zero duplicate versions on unchanged reruns.
- **`cum_contractor_annual_awards`:** Sequential `Y-1 FULL OUTER JOIN Y` across real `2018` to `2025` `infra_year` partitions producing `8,634` contractor-year rows with exact `DECIMAL(18,2)` cumulative totals, award history arrays, and datelist bitmasks.
- **dbt verification:** `uv run dbt build --project-dir dbt --profiles-dir dbt` passes `46/46` (`9` models, `37` data tests) in `0.58s`.

## See also

- [Accepted architecture decisions and layers](../architecture/accepted-decisions-and-layers.md)
- [Phase 3 contracts, dbt, and KPIs](phase-3-contracts-dbt-and-kpis.md)
