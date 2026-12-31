# System architecture: InfraPulse PH

InfraPulse PH implements a Two-Tier 100% FOSS medallion lakehouse (`CAP-01` to `CAP-16`), ODCS v3 data contracts, exact `DECIMAL(18,2)` financial reconciliation, zero-JVM Delta Lake + Iceberg export, `dbt-duckdb` SCD2 and cumulative marts, evaluated AI triage, Hybrid Semantic Search (`BM25` + dense + RRF), SQLAlchemy 2.0 + Alembic `PostgreSQL + pgvector` OLTP stores, runtime OpenLineage/OPA/OpenTofu governance, and a static interactive civic-ledger web app.

For a 1-page executive summary, see [docs/EXECUTIVE-BRIEF.md](EXECUTIVE-BRIEF.md). For the full Cloud-to-FOSS Rosetta Stone and monthly FinOps TCO comparison, see [docs/ROSETTA-STONE-FINOPS.md](ROSETTA-STONE-FINOPS.md). For a plain-English beginner walkthrough of these layers, see [docs/START-HERE.md](START-HERE.md). For deep architectural tradeoffs, rejected alternatives, failure modes, and interview preparation, see [docs/WHY-AND-HOW.md](WHY-AND-HOW.md) and [docs/INTERVIEW-PLAYBOOK.md](INTERVIEW-PLAYBOOK.md).

## End-to-end architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/end-to-end-architecture-dark.svg">
  <img src="assets/diagrams/end-to-end-architecture-light.svg" alt="Five-stage open-source data engineering and applied-AI architecture from Philippine public datasets through Pydantic v2 contracts, 6-rule DQ gate, DuckDB medallion and dbt-duckdb models, to Parquet exports, FastAPI, and static React ECharts civic ledger.">
</picture>

Data moves left to right across five verifiable stages: public acquisition (`fetch.py` with SHA-256 digests), schema-drift and 6-rule DQ enforcement (isolating blocking defects to `quarantine_projects` before Silver promotion), idempotent DuckDB Silver/Gold modeling plus `dbt-duckdb` tests, applied-AI evaluation and multi-format exports, and zero-cost serving via GitHub Pages and FastAPI. For an interactive browser explorer with pan, zoom, and dark/light controls, open [end-to-end-dataflow.html](../web/public/diagrams/end-to-end-dataflow.html).

## Layer boundaries

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/layer-boundaries-dark.svg">
  <img src="assets/diagrams/layer-boundaries-light.svg" alt="Six-layer architectural stack showing strict module ownership and I/O trust contracts from public dataset acquisition and Pydantic contracts through DuckDB medallion storage, dbt-duckdb marts, applied-AI evaluation, and FastAPI plus static web serving.">
</picture>

1. **Acquisition (`src/infrapulse/fetch.py`, `src/infrapulse/ingest_dlt.py`):** Downloads BetterGov.PH DPWH CSV, PSA PSGC regions/provinces JSON, and Open-Meteo daily archive JSON with SHA-256 `manifest.json`, plus `dlt` incremental merge ingestion with bounded 429 backoff and JSONL DLQ.
2. **Contracts, governance, and IaC (`contracts/*.odcs.yaml`, `src/infrapulse/contracts.py`, `lineage.py`, `openlineage_emitter.py`, `policies/opa/`, `infra/opentofu/`):** Enforces ODCS v3 YAML contracts (`SchemaDriftError`), ADR-0002 DQ SLA gates, runtime OpenLineage v2 events (`START`/`COMPLETE`/`FAIL`), OPA Rego RBAC/masking policies, and OpenTofu HCL for SeaweedFS.
3. **Medallion lakehouse (`src/infrapulse/warehouse.py`, `lakehouse.py`, `templates/`, `spark_runner.py`):** Executes exact `DECIMAL(18,2)` Bronze/Silver/Gold builds (`0.00` PHP drift), 6-rule DQ quarantine, AWAP atomic staging swaps, zero-JVM `delta-rs` Delta Lake + zero-duplication Iceberg v2 export, config-driven medallion ETL templates, and bounded local PySpark batch + Structured Streaming parity (`pytest -m spark`).
4. **Analytics engineering (`dbt/`, `orchestration/dagster/`) and exports (`src/infrapulse/export.py`):** Runs modular `dbt-duckdb` staging and mart SQL models (`46/46` checks including `dim_project_status_scd2`, `dim_contractor_scd2`, and `cum_contractor_annual_awards`), Tier 2 Dagster `2018` to `2025` partitioned assets, and partitioned Parquet/CSV/Gold JSON exports.
5. **Applied AI, Hybrid Search, and feature store (`src/infrapulse/triage.py`, `eval.py`, `search.py`, `features.py`, `stores/`, `alembic/`):** Resolves the 64.5% generic DPWH work-type skew (`0.9802` macro F1), persists HITL reviews and append-only audit logs via SQLAlchemy 2.0 + Alembic (WAL SQLite in Tier 1, `PostgreSQL 17 + pgvector` HNSW in Tier 2), serves Hybrid Semantic Search (`Recall@5`/`MRR`/`NDCG@5` = `1.0`), and exports Delta-pinned Parquet feature snapshots logged to `MLflow OSS`.
6. **Serving and observability (`src/infrapulse/api.py`, `web/`, `notebooks/`):** Exposes versioned FastAPI `/api/v1` (`v0.6.0`) with RFC 7807 errors, OpenTelemetry spans, and Prometheus `/metrics`, alongside the dual-theme static React + ECharts app and browser-executed Marimo WASM `/notebook/`.

## Cloud-to-OSS equivalence matrix

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/cloud-to-oss-equivalence-dark.svg">
  <img src="assets/diagrams/cloud-to-oss-equivalence-light.svg" alt="Visual 1-to-1 mapping of eight enterprise cloud data platform capabilities across AWS, GCP, and Azure to InfraPulse PH zero-cost open-source implementations.">
</picture>

Every enterprise cloud pattern maps 1-to-1 to a free open-source component used in InfraPulse PH:

| Architectural capability | AWS equivalent | GCP equivalent | Azure equivalent | InfraPulse PH ($0 OSS implementation) |
|---|---|---|---|---|
| Raw object lakehouse storage | Amazon S3 (Bronze/Silver/Gold Parquet) | Google Cloud Storage | Azure Data Lake Storage Gen2 | Local filesystem + partitioned Parquet under `data/exports/{bronze,silver,gold}/` |
| Analytical MPP warehouse | Amazon Redshift / Athena | BigQuery | Azure Synapse / Fabric | Embedded DuckDB (`data/warehouse/infrapulse.duckdb`) |
| SQL transformation & lineage | AWS Glue / dbt Cloud | Dataform / dbt Cloud | Azure Data Factory / dbt Cloud | Local `dbt-duckdb` (`dbt/models/{staging,marts}/`) + `lineage_manifest.json` |
| Pipeline orchestration | Amazon MWAA (Airflow) / Step Functions | Cloud Composer / Workflows | Azure Data Factory | GitHub Actions scheduled workflows + CLI `infrapulse build` |
| Data contracts & DQ monitoring | AWS Glue Data Quality / Deequ | Dataplex Data Quality | Microsoft Purview | Pydantic v2 contracts + DuckDB SQL assertions + `meta_dq_runs` SLA gates |
| Dead-letter / quarantine store | S3 quarantine prefix / SQS DLQ | GCS quarantine bucket / Pub/Sub DLQ | ADLS quarantine zone | DuckDB `quarantine_records` / `quarantine_projects` with raw JSON payload |
| REST API & OpenAPI service | API Gateway + AWS Lambda / ECS | Cloud Run | Azure Container Apps | FastAPI `/api/v1` with RFC 7807 errors + `docs/openapi.json` |
| Applied AI & model evaluation | Amazon Bedrock + Model Eval | Vertex AI + GenAI Eval | Azure AI Foundry | Deterministic zero-key baseline + pluggable Gemini/Ollama/Claude adapter + `eval/` |
| Static BI & portfolio web app | CloudFront + S3 / QuickSight | Cloud CDN / Looker Studio | Azure Static Web Apps / Power BI | GitHub Pages static React + TypeScript + Apache ECharts over compact Gold JSON |
| Containerized reproducibility | Amazon ECR + ECS | Artifact Registry | Azure Container Registry | Multi-stage `Dockerfile` + `docker-compose.yml` |
