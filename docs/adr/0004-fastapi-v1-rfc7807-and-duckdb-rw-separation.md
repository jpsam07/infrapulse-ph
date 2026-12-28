# 0004: Expose versioned FastAPI /api/v1 endpoints with RFC 7807 errors and DuckDB read/write separation

The platform needs a typed HTTP interface for KPIs, project filtering, data-quality audits, AI triage, and human-review queue resolution that stays lightweight and locally runnable without an external database server.

We will build `src/infrapulse/api.py` with FastAPI under `/api/v1` (plus `/health` and `/ready`), returning RFC 7807 (`application/problem+json`) error payloads, exporting a checked-in OpenAPI schema (`docs/openapi.json`), and persisting `human_review_queue` resolutions directly in DuckDB using explicit read-only vs short-lived write connection helpers.

## Endpoint surface

- Health: `GET /health`, `GET /ready`
- KPIs: `GET /api/v1/kpis/regional`, `GET /api/v1/kpis/contractors` (with HHI), `GET /api/v1/kpis/rainfall-vs-spend`
- Projects: `GET /api/v1/projects` (`limit`/`offset` pagination, filters for `region_key`, `infra_year`, `has_psgc_mismatch`, `cost_exceeds_abc`, and text search `q`)
- Data quality: `GET /api/v1/dq/runs`, `GET /api/v1/dq/quarantine`
- Triage & review: `POST /api/v1/triage`, `GET /api/v1/review-queue`, `PATCH /api/v1/review-queue/{review_id}` (`approved`, `overridden`, `dismissed` with reviewer note)

## Considered options

- **Separate SQLite database for review queue writes:** Avoids DuckDB single-writer locking, but splits analytical truth and triage audit logs across two database files and complicates local reproduction.
- **PostgreSQL sidecar:** Standard in multi-tenant production, but adds mandatory Docker container overhead for every local test run.

## Consequences

- Read endpoints open short-lived `read_only=True` DuckDB connections; write endpoints (`POST /api/v1/triage`, `PATCH /api/v1/review-queue/{review_id}`) acquire a serialized write lock around short transactions so local concurrent reads do not fail.
- FastAPI integration tests run 100% offline against temporary DuckDB fixtures via `httpx`/`TestClient`.
