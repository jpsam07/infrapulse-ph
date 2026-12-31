## Why

InfraPulse PH currently stores `abc_php` and `contract_cost_php` as binary floating-point `DOUBLE` values (`src/infrapulse/warehouse.py`), embeds dataset schemas and SLA thresholds in Python (`src/infrapulse/contracts.py`), exports plain local Parquet files without an ACID transaction log (`src/infrapulse/export.py`), and overwrites dimensions in place without revision history or multi-year contractor accumulation. On PHP 547.60B of real Philippine flood-control contracts, floating-point drift prevents centavo-exact financial reconciliation, plain Parquet lacks atomic rollback and time travel, and in-place overwrites lose agency revision history.

Phase 10 upgrades the Tier 1 core lakehouse (`$0`, offline, zero-JVM, under 10 seconds in CI) to production-grade financial integrity, open table formats, atomic publishing, and historical dimensional modeling per [ADR-0008](../../../../docs/adr/0008-delta-rs-xtable-and-seaweedfs-lakehouse.md) and [ADR-0009](../../../../docs/adr/0009-decimal-financial-integrity-awap-scd2-and-cumulative-marts.md).

## What Changes

- Add a versioned Open Data Contract Standard (ODCS) YAML contract at `contracts/bettergov_flood_control.odcs.yaml` and load required columns, types, and SLA thresholds from it in `src/infrapulse/contracts.py`.
- Migrate monetary columns (`abc_php`, `contract_cost_php`) from `DOUBLE` to exact `DECIMAL(18, 2)` across Bronze, Silver, Quarantine, and Gold tables in `src/infrapulse/warehouse.py` and `dbt/`, and enforce a centavo-exact reconciliation gate (`bronze_raw_php == silver_valid_php + quarantine_php`).
- Wrap Gold publishing in an Audit-Write-Audit-Publish (AWAP) staging swap that aborts and leaves the prior valid Gold snapshot untouched if any reconciliation or SLA assertion fails.
- Add `dlt` incremental state ingestion (`src/infrapulse/ingest_dlt.py`) with bounded retry/429 handling and dead-letter quarantine alongside the existing SHA-256 provenance manifest.
- Add a zero-JVM Delta Lake (`delta-rs` / `deltalake`) lakehouse writer (`src/infrapulse/lakehouse.py`) with time-travel version verification and Apache XTable Iceberg metadata export over the same Parquet files.
- Add real-data Slowly Changing Dimension Type 2 (`dim_contractor_scd2`, `dim_project_status_scd2`) and sequential `infra_year` (`2018` to `2025`) cumulative (`cum_contractor_annual_awards`) `dbt-duckdb` marts with offline tests backed by a two-snapshot real-row revision fixture.

## Capabilities

### New Capabilities
- `lakehouse-core-and-financial-integrity`: ODCS YAML contract loading, exact `DECIMAL(18, 2)` monetary arithmetic with centavo reconciliation, `dlt` incremental state ingestion, zero-JVM `delta-rs` Delta Lake with Apache XTable Iceberg export, and AWAP atomic publish (`CAP-11`).
- `dimensional-scd2-and-cumulative-marts`: Real-data SCD Type 2 revision tracking (`dim_contractor_scd2`, `dim_project_status_scd2`) and sequential `infra_year` cumulative contractor activity modeling (`cum_contractor_annual_awards`) with datelist bitmasks (`CAP-12`).

### Modified Capabilities
<!-- No existing OpenSpec specs exist prior to Phase 10. -->

## Impact

- **Python modules:** `src/infrapulse/contracts.py`, `src/infrapulse/warehouse.py`, `src/infrapulse/lineage.py`, `src/infrapulse/export.py`, `src/infrapulse/cli.py`, plus new `src/infrapulse/ingest_dlt.py` and `src/infrapulse/lakehouse.py`.
- **Contracts and dbt:** New `contracts/bettergov_flood_control.odcs.yaml`, updated `dbt/` models for `DECIMAL(18, 2)`, and new `dbt/models/marts/dim_contractor_scd2.sql`, `dim_project_status_scd2.sql`, and `cum_contractor_annual_awards.sql`.
- **Dependencies:** Adds OSI-approved FOSS Python packages `deltalake` (Apache-2.0), `dlt` (Apache-2.0), and `pyyaml` (MIT) to `pyproject.toml` (exact versions verified before install).
- **Tier boundary and non-goals:** Keeps Tier 1 100% offline, zero-JVM, and under 10 seconds in CI. Defers Tier 2 Docker Compose (`SeaweedFS`, `Dagster`, `PostgreSQL + pgvector`, `Unity Catalog OSS`, `Marquez`, `OPA`, `MLflow OSS`) and PySpark parity to Phases 11 and 12.
