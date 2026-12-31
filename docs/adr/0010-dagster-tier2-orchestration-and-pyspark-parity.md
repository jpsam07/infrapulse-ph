# 0010: Adopt Dagster for Tier 2 orchestration and config-driven ETL templates with PySpark parity

[ADR-0001](0001-dbt-duckdb-and-github-actions-orchestration.md) selected GitHub Actions cron workflows for zero-cost scheduled refreshes, which fits Tier 1 CI and static Pages deploys but lacks asset-aware lineage scheduling, partition backfills, sensor-based retries, and local orchestrator observability. Separately, enterprise data teams frequently standardize on config-driven medallion ETL templates and PySpark (`MERGE INTO` plus Structured Streaming `foreachBatch`), yet running a full Spark cluster for a 9,855-row dataset would be single-node overengineering.

We will keep GitHub Actions for Tier 1 CI/CD and GitHub Pages while adopting **Dagster** (Apache-2.0) software-defined assets in Tier 2 (`--profile lakehouse`) to orchestrate `dlt` ingestion, AWAP warehouse builds, `dbt-duckdb` models, Delta/XTable exports, and `infra_year` partition backfills. Alongside the DuckDB/Polars default engine, we will implement a config-driven reusable medallion ETL template contract and a bounded local **PySpark** parity runner (`pytest -m spark`) covering batch `MERGE INTO` and micro-batch Structured Streaming with checkpointing and idempotent `foreachBatch` writes.

## Considered options

- **Apache Airflow for Tier 2 orchestration:** Industry staple, but requires heavier multi-container scheduler/webserver/metastore memory overhead and task-centric DAGs rather than asset-centric data lineage.
- **Make PySpark the default Tier 1 execution engine:** Demonstrates Spark directly, but adds JVM startup latency and multi-hundred-MB dependencies that break the sub-10-second Tier 1 CI budget on a compact dataset.
- **GitHub Actions only:** Keeps zero containers, but cannot demonstrate partition backfills, asset materialization graphs, or production orchestrator parity locally.

## Consequences

- `orchestration/dagster/` owns Tier 2 asset graphs and backfill jobs while reusing the exact Python and `dbt` entrypoints tested in Tier 1.
- `pytest -m spark` runs in a dedicated non-blocking CI job and via `make spark-test`, proving PySpark batch and streaming parity without slowing default Tier 1 commits.
- [ADR-0001](0001-dbt-duckdb-and-github-actions-orchestration.md) remains valid for Tier 1 CI/CD and Pages; this ADR extends orchestration for Tier 2 production parity.
