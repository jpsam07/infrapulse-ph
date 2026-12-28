# Tech Stack

- **Language & Packaging:** Python 3.11+, managed with `uv`
- **Analytical Warehouse:** DuckDB (Bronze, Silver, Gold medallion SQL layers)
- **HTTP Ingestion:** `httpx` with SHA-256 provenance manifests
- **Testing & Quality:** `pytest`, `ruff`
- **Planned Milestone 2:** FastAPI REST service, evaluated AI classification with offline deterministic stub + optional Claude/Gemini adapter
- **Planned Milestone 3:** BI exports (CSV/Parquet), static KPI report, `Dockerfile`, GitHub Actions CI, `docs/BRD-FRD.md`, `docs/SOURCE_TO_TARGET_MAPPING.md`, `docs/RUNBOOK.md`
