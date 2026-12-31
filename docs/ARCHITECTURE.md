# System architecture: InfraPulse PH

InfraPulse PH is a Two-Tier, 100% free open-source data platform covering the full five-stage Data Engineering Lifecycle (Generation, Ingestion, Storage, Transformation, and Serving with Reverse ETL feedback) alongside an evaluated Data Science, Classical ML, Supervised NLP, and Hybrid Search stack.

For a 5-minute plain-English tutorial, see [docs/GETTING-STARTED.md](GETTING-STARTED.md). For engineering tradeoffs and rejected options, see [docs/DESIGN-TRADEOFFS.md](DESIGN-TRADEOFFS.md). For statistical, ML, and geospatial methodology, see [docs/METHODOLOGY.md](METHODOLOGY.md).

## End-to-end architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/end-to-end-architecture-dark.svg">
  <img src="assets/diagrams/end-to-end-architecture-light.svg" alt="Five-stage open-source data engineering and applied ML/AI architecture from Philippine public datasets through ODCS/Pydantic contracts, DuckDB and dbt-duckdb Gold marts, statistical and ML evaluation, to Reverse ETL, FastAPI, Superset, and static React/Leaflet/ECharts civic ledger.">
</picture>

For an interactive browser explorer with pan, zoom, and theme switching, open [end-to-end-dataflow.html](../web/public/diagrams/end-to-end-dataflow.html) or [warehouse-erd.html](../web/public/diagrams/warehouse-erd.html).

## Five-stage data engineering lifecycle and closed-loop serving

1. **Generation & Acquisition (`src/infrapulse/fetch.py`, `src/infrapulse/ingest_dlt.py`):** Pulls BetterGov.PH DPWH CSV (`9,855` rows), PSA PSGC JSON (`17` regions, `81` provinces), and Open-Meteo daily archive JSON (`11,688` rows) with SHA-256 `manifest.json`, plus `dlt` incremental merge ingestion (`--use-dlt`) with bounded 429 backoff and JSONL DLQ. Every pipeline record standardizes four lifecycle timestamps (`event_time`, `ingestion_time`, `process_time`, `processing_time`).
2. **Contracts & Governance (`contracts/*.odcs.yaml`, `src/infrapulse/contracts.py`, `lineage.py`, `openlineage_emitter.py`, `policies/opa/`, `infra/opentofu/`):** Enforces ODCS v3 YAML contracts (`SchemaDriftError`), ADR-0002 DQ SLA gates, runtime OpenLineage v2 events (`START`/`COMPLETE`/`FAIL`), OPA Rego RBAC/masking policies, and OpenTofu HCL for `SeaweedFS`.
3. **Storage & Medallion Lakehouse (`src/infrapulse/warehouse.py`, `lakehouse.py`, `templates/`, `spark_runner.py`):** Executes exact `DECIMAL(18,2)` Bronze/Silver/Gold builds (`0.00 PHP` centavo drift), 7-rule DQ quarantine isolation, AWAP atomic staging swaps, zero-JVM `delta-rs` Delta Lake with `compact_and_vacuum()` housekeeping and zero-duplication Iceberg v2 metadata export, config-driven medallion ETL templates, and bounded local PySpark batch + Structured Streaming parity (`pytest -m spark`).
4. **Transformation & Semantic Truth (`dbt/`, `orchestration/dagster/`, `src/infrapulse/semantic.py`):** `dbt-duckdb` builds governed staging and mart models (`61/61` checks passing), including `dim_project_status_scd2`, `dim_contractor_scd2`, `cum_contractor_annual_awards`, `gold_verified_work_type_overrides`, and `obt_flood_control_serving`. `semantic.py` ensures `export.py`, `api.py`, `ml_risk.py`, and BI exports all query the exact same `dbt` Gold marts (`semantic_source: "dbt_gold_marts"`).
5. **Serving, Applied ML/AI, and Reverse ETL (`src/infrapulse/export.py`, `stats.py`, `ml_risk.py`, `triage.py`, `eval.py`, `search.py`, `features.py`, `api.py`, `stores/`, `web/`, `notebooks/`):**
   - **BI & Civic Serving:** Exports partitioned Parquet/CSV (`obt_flood_control_serving.parquet`), static Gold JSON (`summary.json`, `eda.json`, `stats.json`, `ml_risk.json`, `search_eval.json`, `projects.json`, `dq.json`, `eval.json`, `blind_eval.json`, `lineage.json`), FastAPI `/api/v1` with OpenTelemetry + Prometheus `/metrics`, Tier 2 `Apache Superset`, and the dual-theme React/Leaflet/ECharts app + Marimo WASM `/notebook/`.
   - **Closed-Loop Reverse ETL (`infrapulse sync-feedback`):** Resolved human-review decisions persisted in SQLAlchemy 2.0 + Alembic (`human_review_queue` + append-only `review_audit_log`) flow back into `dbt` Gold (`gold_verified_work_type_overrides`) and `eval/feedback_labels.jsonl` without mutating Bronze or Silver.

## Layer boundaries

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/layer-boundaries-dark.svg">
  <img src="assets/diagrams/layer-boundaries-light.svg" alt="Six-layer architectural stack showing strict module ownership from public acquisition and ODCS/Pydantic contracts through DuckDB and Delta lakehouse storage, dbt-duckdb Gold semantic marts, statistical/ML/NLP/search evaluation, and FastAPI, Superset, and static web serving.">
</picture>

## Two-Tier Execution Contract

| Tier | Goal | Services and compute | Runtime and cost |
|---|---|---|---|
| **Tier 1 (Default, embedded)** | Deterministic offline CI, zero-login public transparency portal, local development | `DuckDB`, `dbt-duckdb`, `dlt`, `delta-rs`, `SciPy`/`statsmodels`/`scikit-learn`, `FastAPI`, WAL SQLite (`SQLAlchemy` + `Alembic`), `React`/`Leaflet`/`ECharts`, `Marimo WASM` | CI in about a minute, `$0/month` on GitHub Pages |
| **Tier 2 (`--profile lakehouse`)** | Multi-user OLTP concurrency, vector HNSW search, visual orchestration, experiment tracking, BI SQL | `SeaweedFS`, `PostgreSQL 17 + pgvector`, `Dagster`, `MLflow OSS`, `Apache Superset`, `FastAPI` | Single laptop or `$25` to `$60/month` VPS |
| **Tier 2 (`--profile observability`)** | Live lineage browsing, policy-as-code checks, and metrics scraping | `Marquez` (OpenLineage), `OPA`, `Prometheus` | Opt-in Docker Compose profile |
| **Scale Parity (`pytest -m spark`)** | Distributed batch `MERGE INTO` and Structured Streaming checkpoint parity | Bounded local `PySpark` | Opt-in local or CI parity job |

## Cloud equivalence and operating cost

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/cloud-to-oss-equivalence-dark.svg">
  <img src="assets/diagrams/cloud-to-oss-equivalence-light.svg" alt="One-to-one mapping of enterprise cloud data platform layers across AWS, GCP, and Databricks/Snowflake to InfraPulse PH open-source Tier 1 and Tier 2 components.">
</picture>

Every managed cloud layer maps 1-to-1 to an OSI-approved open-source component using open wire protocols (S3 HTTP, Delta/Iceberg, ANSI SQL, OpenLineage v2, OTLP, OpenAPI 3.1):

| Layer | Managed cloud (AWS / GCP / Databricks) | InfraPulse PH Tier 1 (`$0`) | InfraPulse PH Tier 2 (Docker Compose) | Wire protocol |
|---|---|---|---|---|
| Object storage | S3 / GCS | Local filesystem (`data/exports/`) | `SeaweedFS` (`Apache-2.0`) | S3 HTTP API |
| Open table format | Delta Lake / BigLake Iceberg | `delta-rs` + Iceberg v2 + `compact_and_vacuum()` | `delta-rs` + `PySpark` parity | Delta Log / Iceberg v2 |
| Ingestion & CDC | Fivetran / AWS DMS | `dlt` merge + 429 backoff + DLQ | `dlt` + `Dagster` assets | JSON / Parquet / HTTP |
| Analytical compute | Snowflake / BigQuery / Redshift | Embedded `DuckDB` (`DECIMAL(18,2)`) | `DuckDB` + bounded `PySpark` | ANSI SQL / Arrow |
| Semantic transformations | dbt Cloud / Dataform | `dbt-duckdb` (`61/61` checks, OBT + SCD2) | `dbt-duckdb` via `Dagster` | SQL + YAML |
| Orchestration | MWAA / Cloud Composer | GitHub Actions + CLI templates | `Dagster` (`2018-2025` partitions) | Python asset DAG |
| Contracts & DQ | Glue DQ / Dataplex DQ | ODCS v3 YAML + Pydantic v2 + 7-rule gate | ODCS v3 + `meta_dq_runs` SLA + chaos tests | ODCS v3 / SQL |
| Lineage & policy | Purview / Lake Formation | Runtime OpenLineage v2 JSONL + OPA Rego | `Marquez` + `OPA` (`--profile observability`) | OpenLineage v2 / Rego |
| Infrastructure as Code | CloudFormation / Terraform BSL | `OpenTofu` HCL (`infra/opentofu/`) | `OpenTofu` provisioning `SeaweedFS` | HCL / S3 API |
| OLTP & vector store | RDS Postgres + Pinecone | SQLAlchemy + Alembic WAL SQLite + `search.py` | `PostgreSQL 17 + pgvector` HNSW | SQL / `pgvector` |
| Classical ML & MLOps | SageMaker / Vertex AI + MLflow | `scikit-learn` + Delta snapshots + MLflow file store | `MLflow OSS` (`Apache-2.0`) | Parquet / MLflow REST |
| API & telemetry | API Gateway + Datadog | `FastAPI` `/api/v1` + OTel + `/metrics` | `FastAPI` + `Prometheus` | OpenAPI 3.1 / OTLP |
| BI & interactive EDA | Tableau / Power BI / QuickSight | Static React + Leaflet + ECharts + Marimo WASM | `Apache Superset` + static web bundle | JSON / SQL / WASM |

### Monthly operating cost comparison

For a small production footprint (`10k` to `1M` contracts, daily batch refreshes, HITL review API, vector search, lineage UI, and public dashboard):

| Cost category | Managed cloud estimate | Tier 2 (Self-hosted 8 GB VPS) | Tier 1 (Embedded + GitHub Pages) |
|---|---|---|---|
| Analytical warehouse & SQL compute | \$300 to \$900 | \$0 (`DuckDB` + `dbt-duckdb`) | \$0 (GitHub Actions) |
| Orchestration (Airflow / Dagster Cloud) | \$250 to \$600 | \$0 (`Dagster` container) | \$0 (GitHub Actions) |
| OLTP + Vector database | \$180 to \$650 | \$0 (`PostgreSQL 17 + pgvector`) | \$0 (WAL SQLite + offline SVD) |
| Governance, lineage & observability | \$250 to \$1,100 | \$0 (`Marquez` + `OPA` + `Prometheus`) | \$0 (OpenLineage JSONL + Rego) |
| MLflow / Feature store / API hosting | \$150 to \$500 | \$0 (`MLflow OSS` + `FastAPI`) | \$0 (Delta Parquet + offline evals) |
| BI hosting & viewer seats | \$120 to \$450 | \$0 (`Apache Superset` + static web) | \$0 (GitHub Pages) |
| VM & object storage | \$100 to \$250 | \$25 to \$60 (4 vCPU / 8 GB NVMe VPS) | \$0 (public APIs + repo fixtures) |
| **Estimated monthly total** | **\$1,350 to \$4,450 / month** | **\$25 to \$60 / month** | **\$0 / month** |

### When to move between tiers

- **Stay on Tier 1 (`$0/month`):** Datasets under ~50M rows, daily batch refresh, offline CI verification, and zero-login public transparency portals.
- **Upgrade to Tier 2 (`$25` to `$60/month`):** Multiple concurrent reviewers writing to `human_review_queue`, `pgvector` HNSW search over 100k+ contracts, visual `Dagster` backfills, `MLflow OSS` UI, and `Apache Superset` SQL dashboards.
- **Move to managed cloud (`$1,350+/month`):** Multi-terabyte tables exceeding single-node memory, strict multi-AZ failover/KMS compliance, or 20+ concurrent ad-hoc SQL analysts. Open wire protocols keep cloud migration a configuration swap rather than a rewrite.
