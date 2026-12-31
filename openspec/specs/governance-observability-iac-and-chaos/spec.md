# governance-observability-iac-and-chaos Specification

## Purpose
Establish the 100% FOSS governance, observability, Infrastructure as Code, composable Tier 2 Docker Compose, and automated chaos-recovery plane across InfraPulse PH while keeping every contract, policy, telemetry, IaC, and chaos test verifiable offline in Tier 1 CI.

## Requirements

### Requirement: Runtime OpenLineage event emission with schema and column-lineage facets
The system SHALL provide `src/infrapulse/openlineage_emitter.py` that emits OpenLineage v2-compatible JSON events (`START`, `COMPLETE`, and `FAIL`) for pipeline runs, including dataset `schema` facets and `columnLineage` facets derived from `src/infrapulse/lineage.py`, writing deterministic JSONL receipts offline in Tier 1 and optionally posting to a Marquez HTTP endpoint when `OPENLINEAGE_URL` is configured in Tier 2.

#### Scenario: Successful warehouse build emits START and COMPLETE OpenLineage events
- **WHEN** a warehouse build runs with OpenLineage emission enabled in offline Tier 1 mode
- **THEN** a JSONL receipt is written containing valid `START` and `COMPLETE` events with matching `runId`, job namespace `infrapulse-ph`, input/output dataset names, schema facets, and column-lineage facets

#### Scenario: Failed build emits FAIL OpenLineage event with error facet
- **WHEN** an audit or contract failure aborts a pipeline run
- **THEN** the emitter records a `FAIL` event referencing the same `runId` and carrying the structured error message facet

### Requirement: OPA Rego policy-as-code for RBAC and column masking
The system SHALL define Open Policy Agent (OPA) Rego policies under `policies/opa/lakehouse_access.rego` and unit tests under `policies/opa/lakehouse_access_test.rego` governing table-level read/write permissions and column-level masking across `public_viewer`, `auditor`, and `platform_admin` roles.

#### Scenario: Public viewer allowed Gold reads but denied raw Quarantine PII/audit mutations
- **WHEN** OPA evaluates a `public_viewer` request against `gold` tables vs. `quarantine` or review-resolution mutations
- **THEN** `gold` read access is allowed with non-public audit columns masked, while `quarantine` writes and review mutations are denied

#### Scenario: Auditor role permitted review-queue triage and quarantine inspection
- **WHEN** OPA evaluates an `auditor` request to read `quarantine` or resolve a `human_review_queue` item
- **THEN** the policy permits the action and records the authorized role decision

### Requirement: OpenTelemetry tracing spans and Prometheus metrics on FastAPI
The system SHALL instrument `src/infrapulse/api.py` with OpenTelemetry tracing spans for API requests and expose a Prometheus-compatible `/metrics` endpoint reporting HTTP request totals, latency histograms, and warehouse DQ/review-queue gauges without requiring an external collector in Tier 1.

#### Scenario: Prometheus /metrics endpoint returns valid text exposition format
- **WHEN** a client sends `GET /metrics` to the FastAPI app
- **THEN** the API responds `200 OK` with Prometheus text exposition metrics including `infrapulse_http_requests_total` and `infrapulse_http_request_duration_seconds`

#### Scenario: OpenTelemetry span wraps API handler execution offline
- **WHEN** a request hits `/api/v1/health` or `/api/v1/triage` with an in-memory span exporter configured in tests
- **THEN** a completed span is recorded with HTTP route and status attributes

### Requirement: OpenTofu HCL for SeaweedFS buckets and least-privilege policies
The system SHALL define MPL-2.0 OpenTofu HCL under `infra/opentofu/` declaring SeaweedFS S3-compatible buckets (`bronze`, `silver`, `gold`, `quarantine`, `lakehouse`) and least-privilege read/write access policies parameterized via variables.

#### Scenario: OpenTofu HCL declares required buckets and least-privilege policies
- **WHEN** the HCL configuration under `infra/opentofu/` is parsed or validated
- **THEN** all five medallion/lakehouse buckets, versioning/lifecycle settings, and separate read-only vs. pipeline-writer policies are declared with zero hardcoded credentials

### Requirement: Composable Tier 2 Docker Compose lakehouse and observability profiles
The system SHALL define `docker-compose.yml` with two opt-in profiles: `--profile lakehouse` (`seaweedfs`, `postgres` with `pgvector`, `dagster`, `api`, `mlflow`, `superset`) and `--profile observability` (`marquez`, `opa`, `prometheus`), using only OSI-approved FOSS images and exposing explicit memory limits and healthchecks.

#### Scenario: Docker Compose config validates both profiles cleanly
- **WHEN** `docker compose --profile lakehouse --profile observability config` (or YAML schema verification in offline CI) runs
- **THEN** all expected services, networks, volumes, healthchecks, and environment wiring resolve with zero syntax errors and zero proprietary or AGPL-restricted images

### Requirement: Automated chaos and failure-injection recovery tests
The system SHALL include `tests/test_chaos_recovery.py` verifying resilience under injected failures: (1) mid-publish AWAP audit failure leaves prior valid Gold untouched, (2) poison-pill malformed rows route to quarantine/DLQ without halting valid rows or causing float drift, and (3) simulated transient source failure recovers cleanly on retry with zero duplicate records.

#### Scenario: Injected AWAP publish failure preserves prior Gold snapshot
- **WHEN** a chaos test injects a reconciliation failure during a second warehouse build
- **THEN** the AWAP staging swap aborts, `meta_pipeline_runs` logs `FAILED`, an OpenLineage `FAIL` event is emitted, and production Gold tables retain the exact row count and totals from the first valid build
