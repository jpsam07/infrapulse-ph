# Production readiness audit receipt (2027-01-01)

> Source: read-only audit of commit ab7023f, GitHub settings, and live source checks
> Collected: 2027-01-01
> Published: 2027-01-01

## Code and CI

| Finding | Evidence |
|---|---|
| Container image lacks `contracts/` | `Dockerfile` copies `src`, `dbt`, and `eval` only. `contracts.py` loads `contracts/bettergov_flood_control.odcs.yaml` |
| MLflow address never set | `MLFLOW_TRACKING_URI` is absent from `docker-compose.yml` |
| Superset cannot open the warehouse | `uv.lock` has DuckDB 2.0.1. A published test of Superset 6.1.0 found its driver runs DuckDB 1.5.6 and rejects files written by 2.0.1 (https://thunderduck.ai/blog/duckdb-bi-superset-metabase) |
| SeaweedFS and OPA have no caller | No reference in `src/` or `orchestration/` beyond a metadata string |
| Alembic migrations never run automatically | Both stores call `create_all` |
| Live fetch has no retry | `fetch_with_backoff` is called only from tests |
| Weekly refresh has not run on its timer | `gh run list --event schedule` returned nothing |
| Browser tests hard-code source totals | `web/e2e/app.spec.ts` expects 9,855 projects and PHP 547.60B |
| API traces are not exported | No tracer provider or exporter is configured outside tests |
| Dependabot alerts and private vulnerability reporting are off | GitHub API |

## Candidate source with unfinished projects

`bettergovph/dpwh-transparency-data` on Hugging Face, license `cc0-1.0`, revision `648ea96af4f7625d606fda0b78803917913a26b7`, last modified 2026-01-22. Queried with DuckDB:

- 248,220 rows and 248,220 distinct `contractId` values, infrastructure years 2016 to 2026.
- Categories containing "flood": 27,534 completed, 5,442 ongoing, 876 for procurement, 131 terminated, 96 not yet started.
- All 9,698 ContractIDs in the current ledger are present.
- No ongoing flood-control contract had a completion date before 2026-01-22, and 6,414 flood-control rows have no completion date. Lateness of ongoing work cannot be measured.
- The official API, `api.transparency.dpwh.gov.ph`, answered a plain request with HTTP 403.
