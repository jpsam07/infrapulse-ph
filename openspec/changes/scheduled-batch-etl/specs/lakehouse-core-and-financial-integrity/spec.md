## ADDED Requirements

### Requirement: Silver matches the current source file
The system SHALL remove projects from Silver and Gold when the current source file no longer lists them or when they are now quarantined, and SHALL keep their earlier versions in project history.

#### Scenario: The publisher removes a project
- **WHEN** a new source file lacks a project that an earlier file contained, and it is built into a kept database
- **THEN** Silver and Gold match a build in an empty database, and the removed project remains in project history

## MODIFIED Requirements

### Requirement: Audit-Write-Audit-Publish (AWAP) atomic Gold swap
The system SHALL build candidate Gold tables into an isolated staging schema or staging path, run financial reconciliation and DQ SLA assertions before publishing, and atomically publish to production Gold only when every audit check passes. Scheduled and `Dagster` builds SHALL enforce the DQ SLA.

#### Scenario: Failed post-write audit rolls back staging publish
- **WHEN** a post-write reconciliation or SLA assertion fails on staged Gold outputs
- **THEN** the AWAP publisher aborts the commit, records a `FAILED` run in `meta_pipeline_runs`, and leaves the last valid production Gold tables and Delta snapshot intact

#### Scenario: Failed SLA keeps Silver and Gold
- **WHEN** an enforced build exceeds the quarantine limit in a database that already has a good build
- **THEN** the build fails, and the Silver and Gold counts and exact totals are the same as before it started

### Requirement: Incremental dlt state ingestion with bounded retries
The system SHALL provide a `dlt` ingestion module (`src/infrapulse/ingest_dlt.py`) that tracks incremental state per source batch, routes malformed poison-pill payloads to a dead-letter quarantine artifact, and preserves SHA-256 provenance manifests. Every live source request SHALL retry connection errors, HTTP 429, and HTTP 5xx with bounded exponential backoff.

#### Scenario: Idempotent rerun produces zero duplicates
- **WHEN** the same real-row fixture batch is ingested twice via `ingest_dlt.py`
- **THEN** the second run preserves exact Silver and Gold row counts with zero duplicate `global_id` records

#### Scenario: Temporary error during a live download
- **WHEN** a source returns HTTP 503 once and then succeeds
- **THEN** the download succeeds without a person's help

#### Scenario: Permanent error
- **WHEN** a source returns HTTP 404
- **THEN** the download fails after one request

#### Scenario: Server asks for a delay
- **WHEN** a source returns HTTP 429 with a `Retry-After` or `X-RateLimit-Reset` value that asks for a wait of up to 120 seconds
- **THEN** the next request waits at least that long

#### Scenario: Rate limit without a stated delay
- **WHEN** a source returns HTTP 429 without either header for 60 seconds and then succeeds
- **THEN** the download succeeds

#### Scenario: Server asks for a longer delay
- **WHEN** the requested wait is more than 120 seconds
- **THEN** the download fails without another request
