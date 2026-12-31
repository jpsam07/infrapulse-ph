# orchestration-templates-and-spark-parity Specification

## Purpose
Provide Tier 2 Dagster software-defined asset orchestration with `infra_year` partition backfills, a config-driven reusable medallion ETL template contract, and bounded local PySpark batch (`MERGE INTO`) plus Structured Streaming (`foreachBatch` + checkpointing) parity without breaking Tier 1's offline zero-JVM CI contract.

## Requirements

### Requirement: Dagster software-defined asset graph with partition backfills
The system SHALL define Dagster software-defined assets under `orchestration/dagster/` covering `dlt` ingestion, AWAP DuckDB warehouse build, `dbt-duckdb` transformations, and Delta Lake / Iceberg metadata export, and SHALL declare static `infra_year` partitions (`2018` to `2025`) supporting targeted partition backfill jobs.

#### Scenario: Asset graph resolves lineage dependencies offline
- **WHEN** the Dagster `Definitions` module in `orchestration/dagster/` is loaded in offline verification
- **THEN** all expected medallion assets, upstream dependency edges, and `infra_year` partition definitions resolve without requiring a running Docker daemon or network access

#### Scenario: Targeted infra_year partition backfill materializes cleanly
- **WHEN** a backfill executes for a single `infra_year` partition against the real-row fixture dataset
- **THEN** only rows for that `infra_year` slice are processed and the resulting partition receipt records exact row counts and `DECIMAL(18, 2)` totals

### Requirement: Config-driven reusable medallion ETL template contract
The system SHALL provide a config-driven medallion ETL template runner under `src/infrapulse/templates/` that reads a declarative YAML pipeline specification (source path, primary key, ODCS contract path, DQ rules, monetary columns, and target medallion layers) and executes Bronze, Silver, Quarantine, and Gold materialization on the default DuckDB engine.

#### Scenario: Declarative YAML spec executes end-to-end medallion build
- **WHEN** `run_medallion_template()` is invoked with the flood-control YAML template spec against real-row fixtures
- **THEN** it validates against the referenced ODCS contract, enforces `DECIMAL(18, 2)` centavo reconciliation, and writes Bronze, Silver, Quarantine, and Gold tables idempotently

#### Scenario: Invalid template spec fails before writing tables
- **WHEN** a template YAML spec omits required keys such as `primary_key` or `contract_path`
- **THEN** Pydantic validation raises a structured error before touching DuckDB or Delta storage

### Requirement: Bounded local PySpark batch MERGE INTO and Structured Streaming parity
The system SHALL provide `src/infrapulse/spark_runner.py` and `tests/test_spark_parity.py` marked with `@pytest.mark.spark` that run in bounded local mode (`local[2]`) over real-row fixtures, demonstrating (1) batch upsert parity (`MERGE INTO` / deduplicated overwrite semantics) with `DECIMAL(18, 2)` totals matching DuckDB to `0.00` PHP and (2) micro-batch Structured Streaming with durable checkpointing and idempotent `foreachBatch` writes.

#### Scenario: PySpark batch parity matches DuckDB centavo totals
- **WHEN** `pytest -m spark` runs the batch parity test against the real two-snapshot fixture
- **THEN** PySpark produces identical deduplicated `contract_id` counts and exact `DECIMAL(18, 2)` `abc_php` and `contract_cost_php` sums matching DuckDB with `0.00` PHP drift

#### Scenario: Structured Streaming foreachBatch checkpoint prevents duplicate reprocessing
- **WHEN** the micro-batch Structured Streaming job processes real-row JSON/CSV micro-batch files with a checkpoint directory and is rerun with no new files
- **THEN** the checkpoint prevents duplicate commits and the sink preserves exact unique `contract_id` row counts

#### Scenario: Default Tier 1 pytest excludes spark tests
- **WHEN** a contributor or CI runs default `uv run pytest -v` without `-m spark`
- **THEN** `@pytest.mark.spark` tests are deselected automatically so Tier 1 CI stays zero-JVM and under 15 seconds
