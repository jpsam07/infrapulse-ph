## 1. Dependencies and ODCS YAML contract

- [x] 1.1 Verify current OSI-approved FOSS versions and licenses for `deltalake`, `dlt`, and `pyyaml`, record raw receipts in `.knowledge/raw/`, and add them to `pyproject.toml`.
- [x] 1.2 Author `contracts/bettergov_flood_control.odcs.yaml` declaring required columns, `DECIMAL(18, 2)` monetary types, and DQ SLA limits.
- [x] 1.3 Update `src/infrapulse/contracts.py` to load and validate against `contracts/bettergov_flood_control.odcs.yaml` with offline unit tests for schema drift and SLA thresholds.

## 2. Exact DECIMAL(18, 2) financial integrity and AWAP staging swap

- [x] 2.1 Replace `parse_float()` / `DOUBLE` monetary storage for `abc_php` and `contract_cost_php` with `Decimal` / `DECIMAL(18, 2)` in `src/infrapulse/warehouse.py`, `src/infrapulse/lineage.py`, and `src/infrapulse/export.py`.
- [x] 2.2 Implement centavo-exact reconciliation (`SUM(bronze_raw_php) == SUM(silver_valid_php) + SUM(quarantine_php)`) and record reconciliation receipts in `meta_dq_runs`.
- [x] 2.3 Implement Audit-Write-Audit-Publish (AWAP) staging build and atomic swap for Gold tables with rollback tests proving failed audits leave production Gold untouched.

## 3. Incremental dlt ingestion and zero-JVM Delta Lake + XTable export

- [x] 3.1 Implement `src/infrapulse/ingest_dlt.py` with hermetic `pipelines_dir`, incremental batch state, bounded 429 exponential backoff, and dead-letter quarantine for malformed payloads.
- [x] 3.2 Implement `src/infrapulse/lakehouse.py` using `deltalake` (`delta-rs`) to commit Bronze, Silver, and Gold Delta tables, verify time-travel version reads, and export Apache XTable / Iceberg metadata pointers without duplicating Parquet files.
- [x] 3.3 Wire CLI entrypoints in `src/infrapulse/cli.py` and add offline tests covering `dlt` idempotent reruns, Delta time travel, and Iceberg metadata export.

## 4. Real-data SCD Type 2 and cumulative dimensional marts

- [x] 4.1 Create a deterministic two-snapshot real-row revision fixture in `tests/fixtures/` (for example, correcting `24EE0036` from Isabela to Palawan) with zero synthetic rows.
- [x] 4.2 Add `dbt/models/marts/dim_contractor_scd2.sql`, `dbt/models/marts/dim_project_status_scd2.sql`, and `dbt/models/marts/cum_contractor_annual_awards.sql` plus `dbt` schema and singular tests.
- [x] 4.3 Add offline pytest tests verifying SCD2 version closing/opening, unchanged-rerun idempotency, and `2018` to `2025` cumulative `DECIMAL(18, 2)` totals and datelist bitmasks.

## 5. Phase 10 verification and knowledge sync

- [x] 5.1 Run full verification suite (`uv run ruff check .`, `uv run pytest -v`, `uv run dbt build --project-dir dbt --profiles-dir dbt`, `bash tool/check_docs.sh`, `bash tool/check_promotion_policy.sh`, `openspec validate --all --strict`).
- [x] 5.2 Update `.knowledge/raw/`, `.knowledge/wiki/`, `conductor/tracks.md`, and `CAPABILITY-MAP.md` statuses (`CAP-11`, `CAP-12`) and verify with `check_evidence.py`.
