# 0001: Use dbt-duckdb for SQL transformations and GitHub Actions for scheduled orchestration

InfraPulse PH needs modular, testable Silver and Gold analytical models and automated periodic refreshes while staying 100% free and open-source with minimal local setup friction.

We will use `dbt-duckdb` for modular Silver/Gold SQL transformations, declarative schema tests, and lineage graphs, paired with GitHub Actions scheduled workflows for zero-cost orchestration. The CLI (`infrapulse build`) remains the single local entrypoint that lands Bronze tables, executes the blocking Data Quality Gate and quarantine, and runs dbt Silver/Gold models.

## Considered options

- **dbt-duckdb + Dagster OSS local asset graph:** Provides a richer local orchestration UI, but adds a heavy Python dependency tree and local daemon overhead unnecessary for a single-repo free portfolio platform. Dagster, Airflow, and Cloud Composer remain mapped in the Cloud-to-OSS Equivalence Matrix in `docs/ARCHITECTURE.md`.
- **Pure Python and DuckDB SQL without dbt:** Minimal dependencies, but sacrifices industry-standard dbt SQL modularity, native schema tests, and generated DAG lineage expected by staff data engineering reviewers.

## Consequences

- `pyproject.toml` adds `dbt-duckdb` (kept compatible with `uv` and Python 3.11+).
- Existing Bronze ingestion and blocking quarantine stay in Python (`src/infrapulse/warehouse.py`) so mid-pipeline crash recovery and row-level JSON quarantine serialization remain strictly transactional before dbt builds Silver and Gold models.
- All dbt tests run 100% offline against committed real-row fixtures in CI.
