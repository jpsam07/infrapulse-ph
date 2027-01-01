## Why

Someone who starts the Tier 2 stack gets nine healthy services that do very little. The `Dagster` container cannot build the warehouse because `contracts/` is missing from the image, and five services are never used by the application. This breaks the "reproducible" and "truthful" production gates.

## What Changes

- The container image includes everything the pipeline reads, and a full build runs inside `Dagster`: ingest, warehouse, dbt, Delta tables, Parquet exports, and a feature snapshot.
- `Marquez` receives lineage and `MLflow` receives runs from that build. If a configured service cannot be reached, the application logs a warning instead of hiding it.
- `Superset` reads the Parquet exports through a DuckDB connection that is set up on start.
- PostgreSQL tables are created and upgraded by Alembic when the API starts. Databases made by earlier versions are adopted without losing rows.
- The containers can write to `data/` on Linux, not only on macOS.
- The stack check builds the warehouse from real fixture rows and proves that each remaining service was used by it.
- **BREAKING:** `SeaweedFS` and its OpenTofu configuration are removed. Nothing reads or writes object storage.
- **BREAKING:** `OPA` and its policies are removed. Nothing asks it for a decision, and the API key already protects the same actions.

Non-goals: a `Dagster` schedule and live downloads (the next phase), new dashboards in `Superset`, request limits, alert rules, and any change to Tier 1, which still needs no Docker.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `governance-observability-iac-and-chaos`: removes the OPA and OpenTofu requirements and changes the Compose service list.
- `serving-semantic-unification-and-feedback`: `Superset` must be able to query Gold data, and every service must have a caller.
- `orchestration-templates-and-spark-parity`: the full pipeline must run inside the container.
- `applied-ai-search-and-pgvector`: Alembic owns the PostgreSQL schema, and container runs reach `MLflow`.

## Impact

- **Files:** `Dockerfile`, `docker-compose.yml`, `infra/`, `policies/`, `orchestration/dagster/`, `src/infrapulse/stores/postgres.py`, `features.py`, `openlineage_emitter.py`, `export.py`, `alembic/`, `tool/check_stack.sh`, `.github/workflows/ci.yml`, and their tests.
- **Docs:** ADR-0019, which supersedes parts of ADR-0008, ADR-0012, and ADR-0013, plus the docs and diagrams that show the removed tools.
- **Dependencies:** the `Superset` image gains `duckdb-engine`. Nothing is added to the Python project.
- **Overlap:** pull request 13 also edits `docker-compose.yml`, `tool/check_stack.sh`, `Makefile`, and the runbook. It must merge first.
