## MODIFIED Requirements

### Requirement: Composable Tier 2 Docker Compose lakehouse and observability profiles
The system SHALL define `docker-compose.yml` with two opt-in profiles: `--profile lakehouse` (`postgres` with `pgvector`, `dagster`, `api`, `mlflow`, `superset`) and `--profile observability` (`marquez`, `prometheus`), using only OSI-approved FOSS images and exposing explicit memory limits and healthchecks.

#### Scenario: Docker Compose config validates both profiles cleanly
- **WHEN** `docker compose --profile lakehouse --profile observability config` (or YAML schema verification in offline CI) runs
- **THEN** all expected services, networks, volumes, healthchecks, and environment wiring resolve with zero syntax errors and zero proprietary or AGPL-restricted images

#### Scenario: Containers write to a mounted data folder on Linux
- **WHEN** the stack runs on Linux with `data/` owned by an ordinary host user
- **THEN** the `api` and `dagster` containers can create files in it, and the host user owns those files

## REMOVED Requirements

### Requirement: OPA Rego policy-as-code for RBAC and column masking
**Reason**: No application code requests a policy decision, and the roles it describes do not exist at runtime.
**Migration**: The API key (`ADR-0018`) protects the same actions. Reintroduce policies together with per-user accounts.

### Requirement: OpenTofu HCL for SeaweedFS buckets and least-privilege policies
**Reason**: The configuration only creates buckets for SeaweedFS, which no application code reads or writes.
**Migration**: Data stays under `data/`. Reintroduce object storage when a second machine needs the tables.
