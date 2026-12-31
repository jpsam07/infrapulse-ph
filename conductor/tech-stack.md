# Tech stack

Locked architectural decisions live in [docs/adr/README.md](../docs/adr/README.md).

- **Language & packaging:** Python 3.11+, managed with `uv`
- **Analytical warehouse & semantic layer:** `DuckDB` (`DECIMAL(18,2)`) + `delta-rs` + `dbt-duckdb` (`61/61` checks, `obt_flood_control_serving`, SCD2, cumulative marts, `gold_verified_work_type_overrides`; `ADR-0001`, `ADR-0008`, `ADR-0009`, `ADR-0013`)
- **Data contracts, ingestion & exports:** ODCS v3 YAML, Pydantic v2, `dlt` incremental merge, partitioned Parquet/CSV + compact Gold JSON snapshots (`ADR-0002`, `ADR-0005`)
- **Applied DS, ML, NLP & Search:** `SciPy`, `statsmodels`, `scikit-learn` (leakage-free `HistGradientBoostingClassifier` delay risk + drift, Tier 1 TF-IDF + Calibrated Logistic Regression NLP, full-corpus `9,698` BM25/SVD/RRF search), optional LLM adapters, `MLflow OSS` (`ADR-0003`, `ADR-0011`, `ADR-0014`)
- **OLTP, API & Tier 2 services:** `FastAPI` `/api/v1` (RFC 7807, OTel, Prometheus), `SQLAlchemy 2.0` + `Alembic` (WAL SQLite Tier 1, `PostgreSQL 17 + pgvector` Tier 2), `SeaweedFS`, `Dagster`, `Apache Superset`, `Marquez`, `OPA`, bounded local `PySpark` (`ADR-0004`, `ADR-0010`, `ADR-0012`)
- **Interactive civic ledger & notebook:** Static React + TypeScript + Vite + Tailwind CSS + `Leaflet` (`BSD-2-Clause`) + Apache ECharts (`Story`, `Overview` + choropleth, `Projects`, `DQ`, `ML & AI Lab`) + Marimo WASM `/notebook/` on GitHub Pages (`ADR-0005`, `ADR-0006`, `ADR-0007`)
- **Testing, linting & ops:** `pytest`, `ruff`, `mypy`, `@axe-core/playwright` E2E + WCAG 2.2 AA checks, multi-stage `Dockerfile`, GitHub Actions CI/CD
