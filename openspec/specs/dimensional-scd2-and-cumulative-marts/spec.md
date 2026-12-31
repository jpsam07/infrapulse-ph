# dimensional-scd2-and-cumulative-marts Specification

## Purpose
Build real-data Slowly Changing Dimension Type 2 (SCD2) revision history tables and a sequential `infra_year` cumulative contractor activity mart with datelist bitmasks in `dbt-duckdb`, verified offline with zero synthetic rows.

## Requirements

### Requirement: Real-data Slowly Changing Dimension Type 2 models
The system SHALL maintain `dim_contractor_scd2` and `dim_project_status_scd2` in `dbt/models/marts/` keyed by business entity identifier, `ingestion_batch_ts`, and `record_hash`, closing superseded rows (`valid_to`, `is_current = false`) and inserting a new current version (`valid_from`, `is_current = true`) whenever tracked attributes change across batches.

#### Scenario: Two-snapshot real-row revision closes prior version and opens new version
- **WHEN** a second real-row snapshot revises a tracked attribute (such as correcting contract `24EE0036` region/province from Isabela to Palawan)
- **THEN** `dim_project_status_scd2` contains two rows for `24EE0036` with non-overlapping `[valid_from, valid_to)` intervals, exactly one row where `is_current = true`, and the historical row preserved with `is_current = false`

#### Scenario: Unchanged rerun emits no duplicate SCD2 versions
- **WHEN** an identical snapshot with the same `record_hash` is processed again
- **THEN** neither `dim_contractor_scd2` nor `dim_project_status_scd2` inserts a new version row

### Requirement: Sequential infra_year cumulative dimensional mart
The system SHALL build `cum_contractor_annual_awards` in `dbt/models/marts/` sequentially across real `infra_year` partitions (`2018` through `2025`) using `Y-1 FULL OUTER JOIN Y` accumulation, storing per-year award history arrays, exact `DECIMAL(18, 2)` cumulative contract value, and a datelist bitmask encoding active years.

#### Scenario: Multi-year contractor accumulation with zero synthetic data
- **WHEN** `dbt build` runs over real DPWH fixture or full-dataset rows spanning `2018` to `2025`
- **THEN** `cum_contractor_annual_awards` produces one row per `(contractor_id, infra_year)` with exact `DECIMAL(18, 2)` cumulative totals matching direct grouped sums and a bitmask whose set-bit count equals the contractor's active award years

#### Scenario: Inactive year preserves prior cumulative state
- **WHEN** a contractor wins awards in year `Y-1` and wins zero awards in year `Y`
- **THEN** the year `Y` row retains the contractor's prior cumulative total and shifts the datelist bitmask with a `0` bit for year `Y`
