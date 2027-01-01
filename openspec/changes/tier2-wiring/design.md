## Context

See proposal.md for motivation. Facts that shape the design:

- `contracts.py` resolves the contract relative to the source tree, so in the image it looks in `/app/contracts`. Loading it in the running container failed with `FileNotFoundError` on 2027-01-01.
- The project writes DuckDB 2.0.1 files. The DuckDB driver that works with Superset 6.1 uses DuckDB 1.5.6, which cannot open them. Both read Parquet.
- `export_feature_snapshot()` and the delay-risk model already log to `MLflow` when `MLFLOW_TRACKING_URI` is set. No container sets it.
- Both PostgreSQL stores call `create_all` before every operation. The vector column and its index are added only by the search store, so an existing database may lack them.
- The application image runs as a non-root user, while Compose mounts the host's `data/` folder.

## Goals / Non-Goals

**Goals:** one build in a container that exercises every remaining service, and an upgrade path that keeps existing review data.

**Non-Goals:** making the optional stack a requirement for Tier 1, or replacing the API key.

## Decisions

### Remove SeaweedFS and OpenTofu

All data fits on one disk: 9,855 projects. Object storage would hold a second copy on the same machine, and the OpenTofu code exists only to create its buckets.

- **Alternative, publish Delta tables to SeaweedFS:** `delta-rs` supports S3, so this is feasible. It adds credentials, a service, and a second copy to keep in sync, with no reader. Revisit when a second machine needs the tables.

### Remove OPA

The API has one operator and one key (ADR-0018). Roles such as `auditor` do not exist at runtime.

- **Alternative, ask OPA on each request:** this needs user identities first, and would make the optional stack a requirement. Revisit together with per-user accounts.

### Extend the Dagster graph instead of adding a second runner

Add two assets that call existing functions: `bi_exports` (`export_bi_artifacts`) after dbt, and `feature_snapshot` (`export_feature_snapshot`) after the Delta export. One materialization then reaches `Marquez`, `MLflow`, and the files `Superset` reads.

### Superset reads Parquet through its own small image

`infra/superset/Dockerfile` extends the pinned image with pinned `duckdb-engine` and `duckdb`. Startup registers one in-memory DuckDB connection, and queries read `/app/data/exports/gold/*.parquet`. Parquet also avoids the file lock that a shared DuckDB file would create between a build and a dashboard.

- **Alternative, copy Gold into PostgreSQL:** adds a second serving copy that can drift.

### Alembic runs on API start and adopts existing databases

The API container runs the migration before the server starts. If the tables exist but Alembic has no record of them, one adoption step adds the missing vector column and index, then marks the first migration as applied. The PostgreSQL stores stop creating tables. The embedded SQLite stores keep doing so, because Tier 1 has no start step, and a test compares the two schemas.

- **Alternative, a separate migration container:** clearer with several API replicas, but there is one.

### Warn when a configured service fails

Lineage and run logging stay best effort, so a build never fails because `Marquez` or `MLflow` is down. Each failure is logged once per call with the service name and error type, without the message, which can hold credentials.

### Run containers as the host user on Linux

Compose sets the user for `api` and `dagster` from variables that default to the image's user. `tool/init_env.sh`, added by pull request 13, writes the host's user and group IDs on Linux. CI proves it with a mounted folder.

## Risks / Trade-offs

- [The Dagster container has a 768 MB limit and may run out during a full build] → Measure with the real dataset before choosing a new limit.
- [Adopting an existing database could damage review data] → Test against a database made by the current code, and tell users to run `make backup-volumes` first.
- [Removing two tools makes the project look smaller] → The ADR records why, and when to bring each one back.
- [The stack check takes longer] → Use fixture rows. CI allows 20 minutes, and the job now takes about 3.

## Migration Plan

1. Merge pull requests 12, 14, and 13 in that order, then update this branch.
2. Users run `make backup-volumes`, pull, and start the stack. The API adopts the database on start.
3. The old SeaweedFS volume is left in place. The runbook says how to delete it.

To roll back, check out the earlier commit and restore the backup.
