# lakehouse-core-and-financial-integrity Specification

## Purpose
Enforce centavo-exact `DECIMAL(18, 2)` financial arithmetic, versioned ODCS YAML data contracts, `dlt` incremental state ingestion, zero-JVM Delta Lake (`delta-rs`) ACID storage with Apache XTable Iceberg metadata export, and Audit-Write-Audit-Publish (AWAP) atomic staging swaps across InfraPulse PH Tier 1 builds.

## Requirements

### Requirement: Versioned ODCS YAML data contract validation
The system SHALL define dataset schemas, exact column types, required fields, and DQ SLA thresholds in `contracts/bettergov_flood_control.odcs.yaml` following the Open Data Contract Standard (ODCS), and `src/infrapulse/contracts.py` SHALL load and validate incoming data against that YAML contract instead of hardcoded Python tuples.

#### Scenario: Missing required column halts Bronze ingestion
- **WHEN** an input flood-control CSV is missing a required column declared in `contracts/bettergov_flood_control.odcs.yaml`
- **THEN** the contract validator raises a schema-drift error before loading Bronze and leaves existing Silver and Gold tables untouched

#### Scenario: SLA threshold loaded from ODCS YAML
- **WHEN** a pipeline run completes DQ evaluation
- **THEN** the SLA gate evaluates quarantine and hygiene rates against the numeric limits declared in `contracts/bettergov_flood_control.odcs.yaml`

### Requirement: Exact DECIMAL(18, 2) financial arithmetic and centavo reconciliation
The system SHALL parse `abc_php` and `contract_cost_php` using Python `Decimal` and store all monetary columns across Bronze, Silver, Quarantine, and Gold tables as exact `DECIMAL(18, 2)` rather than `DOUBLE`, and SHALL verify centavo-exact reconciliation across medallion layers.

#### Scenario: Centavo-exact Bronze equals Silver plus Quarantine reconciliation
- **WHEN** the warehouse build promotes valid Bronze rows to Silver and isolates blocking defects into Quarantine
- **THEN** `SUM(bronze_raw_php)` equals `SUM(silver_valid_php) + SUM(quarantine_php)` to exact `0.00` PHP difference in `DECIMAL(18, 2)` for both `abc_php` and `contract_cost_php`

#### Scenario: Invalid monetary string routes to Quarantine without float coercion
- **WHEN** a source record contains a malformed or negative monetary value
- **THEN** the DQ gate routes the row to Quarantine with its raw value preserved and zero binary float coercion occurs

### Requirement: Audit-Write-Audit-Publish (AWAP) atomic Gold swap
The system SHALL build candidate Gold tables into an isolated staging schema or staging path, run post-write financial reconciliation and DQ SLA assertions on the staged tables, and atomically publish to production Gold only when every audit check passes.

#### Scenario: Failed post-write audit rolls back staging publish
- **WHEN** a post-write reconciliation or SLA assertion fails on staged Gold outputs
- **THEN** the AWAP publisher aborts the commit, records a `FAILED` run in `meta_pipeline_runs`, and leaves the last valid production Gold tables and Delta snapshot intact

### Requirement: Incremental dlt state ingestion with bounded retries
The system SHALL provide a `dlt` ingestion module (`src/infrapulse/ingest_dlt.py`) that tracks incremental state per source batch, handles simulated HTTP 429 rate limits with bounded exponential backoff, routes malformed poison-pill payloads to a dead-letter quarantine artifact, and preserves SHA-256 provenance manifests.

#### Scenario: Idempotent rerun produces zero duplicates
- **WHEN** the same real-row fixture batch is ingested twice via `ingest_dlt.py`
- **THEN** the second run preserves exact Silver and Gold row counts with zero duplicate `contract_id` records

### Requirement: Zero-JVM Delta Lake storage with time travel and Apache XTable export
The system SHALL write Bronze, Silver, and Gold tables as ACID Delta Lake tables using zero-JVM `delta-rs` (`deltalake`), support reading prior table versions by snapshot version number, and export Apache Iceberg metadata pointers via Apache XTable (or deterministic Iceberg metadata translator when XTable CLI is invoked) without duplicating underlying Parquet data files.

#### Scenario: Time-travel query reads prior Delta snapshot version
- **WHEN** two successive batches commit to a Gold Delta table creating versions `0` and `1`
- **THEN** querying version `0` returns the exact prior snapshot row count and totals while version `1` returns the updated state

#### Scenario: Iceberg metadata export shares Parquet data files
- **WHEN** the lakehouse exporter runs Iceberg metadata export on a Delta table
- **THEN** valid Iceberg metadata files are generated pointing to the existing Delta Parquet files with zero duplicated Parquet data bytes
