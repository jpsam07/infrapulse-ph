# serving-semantic-unification-and-feedback Specification

## Purpose
Establish `dbt` Gold marts and `obt_flood_control_serving` as the single governed semantic serving layer for static exports, FastAPI endpoints, BI tools, and ML pipelines; close the Reverse ETL human-review feedback loop back into Gold and evaluation datasets; add Delta Lake compaction/vacuum housekeeping and four standardized lifecycle timestamps; and right-size Tier 2 Docker Compose services so every container participates in a live end-to-end flow.

## Requirements

### Requirement: Single governed dbt Gold semantic serving layer
The system SHALL materialize `dbt/models/marts/obt_flood_control_serving.sql` joining `fct_flood_projects`, conformed PSGC/contractor/date dimensions, regional rainfall rollups, and verified human-review overrides, and SHALL cut over `src/infrapulse/export.py` and `src/infrapulse/api.py` so all KPI, regional, contractor, rainfall, SCD2, cumulative, and project serving queries read from governed `dbt` Gold models rather than legacy `warehouse.py` views.

#### Scenario: Exports and API match dbt Gold semantic totals to the centavo
- **WHEN** `uv run dbt build --project-dir dbt --profiles-dir dbt` and `uv run infrapulse export-bi` run against real public fixtures
- **THEN** `obt_flood_control_serving` passes all schema and singular dbt tests, and KPI totals returned by `export.py` and `GET /api/v1/*` match `dbt` Gold mart totals with zero drift

### Requirement: Closed-loop Reverse ETL human-review feedback
The system SHALL provide `infrapulse sync-feedback` and `dbt/models/marts/gold_verified_work_type_overrides.sql` to materialize resolved `human_review_queue` decisions from SQLAlchemy OLTP storage back into Gold analytics and `eval/feedback_labels.jsonl` without mutating Bronze or Silver tables.

#### Scenario: Resolved human review propagates into Gold overrides and feedback dataset
- **WHEN** a pending contract in `human_review_queue` is resolved with an analyst-verified work type and `infrapulse sync-feedback` runs followed by `dbt build`
- **THEN** `gold_verified_work_type_overrides` and `obt_flood_control_serving` reflect the latest verified work type, `eval/feedback_labels.jsonl` records the labeled contract deterministically, and Bronze/Silver rows remain unchanged

### Requirement: Delta Lake housekeeping and four lifecycle timestamps
The system SHALL implement `compact_and_vacuum()` in `src/infrapulse/lakehouse.py` (exposed via CLI and tested offline) to compact small Parquet files and enforce snapshot retention without altering row counts or `DECIMAL(18,2)` totals, and SHALL standardize `event_time`, `ingestion_time`, `process_time`, and `processing_time` metadata across Bronze, Silver, and Gold pipelines.

#### Scenario: Delta compaction preserves exact row counts and centavo totals
- **WHEN** `compact_and_vacuum()` runs after multiple incremental commits on a real-fixture Delta table in Tier 1 offline tests
- **THEN** the compacted Delta table preserves identical row count and exact `DECIMAL(18,2)` contract cost sum while recording valid lifecycle timestamps

### Requirement: Right-sized Tier 2 BI serving and observability profiles
The system SHALL let `Apache Superset` (`Apache-2.0`) in Tier 2 `--profile lakehouse` query the exported Gold data, SHALL run only services that the application uses during a normal pipeline run or request, and SHALL retain `PySpark` as opt-in `pytest -m spark`.

#### Scenario: Superset queries exported Gold data
- **WHEN** the pipeline has exported Gold data and a user opens the preconfigured database connection in `Apache Superset`
- **THEN** a query returns the same project count and exact contract cost total as the dbt Gold mart

#### Scenario: Every running service is used by the application
- **WHEN** the stack check runs the pipeline and calls the API in a fresh stack
- **THEN** it finds the review in PostgreSQL, the build's lineage in `Marquez`, the feature snapshot run in `MLflow`, the API target in `Prometheus`, and the exported totals in `Apache Superset`, without the check writing to those services directly

#### Scenario: Tier 2 compose configuration validates cleanly without unwired services
- **WHEN** both Compose profiles are validated, and offline CI runs without a Docker daemon
- **THEN** only services the application uses are listed, and the default tests pass
