# Tech stack

Locked architectural decisions live in [docs/adr/README.md](../docs/adr/README.md).

- **Language & packaging:** Python 3.11+, managed with `uv`
- **Analytical warehouse & transformations:** DuckDB + `dbt-duckdb` (Bronze/Silver/Gold medallion SQL models and schema tests; ADR-0001)
- **Data contracts & exports:** Pydantic v2 + DuckDB SQL assertions, partitioned Parquet/CSV + compact Gold JSON snapshots (ADR-0002, ADR-0005)
- **HTTP ingestion:** `httpx` with SHA-256 provenance manifests
- **Applied AI & evaluation:** 6-class taxonomy, 150-row real eval set, deterministic zero-key offline baseline + optional Gemini/Ollama/Claude adapter (ADR-0003)
- **Backend API:** FastAPI `/api/v1` with RFC 7807 errors, OpenAPI export, and DuckDB read/write separation (ADR-0004)
- **Interactive portfolio app:** Static React + TypeScript + Vite + Tailwind CSS + Apache ECharts deployed free on GitHub Pages (ADR-0005)
- **EDA & data storytelling:** Reactive Marimo Python/DuckDB notebook (`notebooks/01_flood_control_story.py`) with zero-setup static HTML export (`web/public/notebooks/flood-control-story.html`)
- **Testing, linting & ops:** `pytest`, `ruff`, Playwright E2E + WCAG 2.2 AA checks, multi-stage `Dockerfile`, GitHub Actions CI/CD
