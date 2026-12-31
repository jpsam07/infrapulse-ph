# Phase 10 lakehouse core and financial integrity verification receipt

- **Captured:** 2026-12-31
- **Branch:** `feat/phase10-gate0-specs-and-adrs`
- **ODCS contract:** `contracts/bettergov_flood_control.odcs.yaml` (`infrapulse-bettergov-flood-control@1.0.0`)
- **FOSS dependencies receipt:** `raw/architecture/phase10-foss-deps-receipt.json` (`deltalake==1.7.0` Apache-2.0, `dlt==1.34.0` Apache-2.0, `PyYAML==6.0.5` MIT, `arro3-core==0.9.1` MIT OR Apache-2.0)

## Observed full real-data build (`phase10-real-build`)

- `bronze_rows`: `9,855`
- `silver_rows_total`: `9,855`
- `quarantined_rows`: `0`
- `psgc_mismatch_rows`: `60`
- `missing_municipality_rows`: `666`
- `weather_rows`: `11,688`
- `sla_status`: `PASS`
- `financial_reconciliation`:
  - `bronze_parseable_abc_php`: `563276984063.20`
  - `silver_abc_php`: `563276984063.20`
  - `quarantine_parseable_abc_php`: `0.00`
  - `abc_diff_php`: `0.00`
  - `bronze_parseable_cost_php`: `547603497105.14`
  - `silver_cost_php`: `547603497105.14`
  - `quarantine_parseable_cost_php`: `0.00`
  - `cost_diff_php`: `0.00`
  - `reconciled`: `true`
- `awap`: `PUBLISHED` (`gold_fact_rows: 9855`, `gold_total_abc_php: 563276984063.20`, `gold_total_cost_php: 547603497105.14`)
- `sql_assertions`: `7/7 passed` (including `silver_exact_decimal_types` verifying `DECIMAL(18,2)`)

## Observed zero-JVM Delta Lake and Iceberg metadata export

- Exported 7 Delta Lake tables (`bronze_flood_projects`, `silver_flood_projects`, `fact_flood_projects`, `dim_location_psgc`, `dim_contractor`, `dim_date`, `fact_weather_daily`) under `data/lakehouse/` via `deltalake==1.7.0`.
- Every table created `_delta_log/` version `0` and Iceberg v2 metadata under `metadata/v1.metadata.json` referencing the active Delta Parquet files with `duplicated_parquet_bytes: 0`.

## Observed dbt-duckdb build on full real dataset

- Command: `uv run dbt build --project-dir dbt --profiles-dir dbt`
- Outcome: `PASS=46 WARN=0 ERROR=0 SKIP=0 TOTAL=46` in `0.58s`
- Models built: 2 staging views, 7 mart tables including `dim_project_status_scd2`, `dim_contractor_scd2`, and `cum_contractor_annual_awards` (`8,634` contractor-year rows spanning `2018` to `2025`).
- Singular tests passing: `assert_positive_contract_costs`, `assert_regional_share_sums_to_100`, `assert_scd2_single_current_row`, `assert_cumulative_matches_direct_sum`.
