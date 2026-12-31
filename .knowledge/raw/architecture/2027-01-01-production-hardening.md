# Production hardening receipt for ADR-0018 (2027-01-01)

Audit of commit `32f0b7d` before the changes:

| Finding | Evidence |
|---|---|
| No authentication on review writes, retraining, or LLM triage | `src/infrapulse/api.py` |
| HTTP 500 returned `str(exc)`, and the Gemini key was a URL parameter, which httpx puts in its error text | `api.py`, `triage.py` |
| API image had no PostgreSQL driver although Compose set `INFRAPULSE_POSTGRES_DSN` | `Dockerfile` |
| Dagster container ran `uv`, which the runtime image does not contain | `docker-compose.yml` |
| Raw URL paths were metric labels, and unhandled errors were not counted | `api.py` |
| Browser tests ran only after a merge to `main` | `.github/workflows/deploy-pages.yml` |
| Known vulnerabilities in locked dependencies: 0 (pip-audit), 0 (npm audit) | Run on 2027-01-01 |

Fixes: ADR-0018, `tests/test_api_security.py`, and the `containers-and-policies` CI job.
