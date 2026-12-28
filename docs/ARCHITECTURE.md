# System architecture: InfraPulse PH

InfraPulse PH implements a medallion lakehouse, declarative data-quality gate, modular dbt transformation layer, evaluated applied-AI triage pipeline, and static interactive portfolio web app on a 100% free open-source stack.

For a plain-English beginner walkthrough of these layers, see [docs/START-HERE.md](START-HERE.md). For deep architectural tradeoffs, rejected alternatives, failure modes, and interview preparation, see [docs/WHY-AND-HOW.md](WHY-AND-HOW.md) and [docs/INTERVIEW-PLAYBOOK.md](INTERVIEW-PLAYBOOK.md).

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

1. **Acquisition (`src/infrapulse/fetch.py`):** Downloads BetterGov.PH DPWH CSV, PSA PSGC regions/provinces JSON, and Open-Meteo daily archive JSON, recording SHA-256 digests, licenses, byte counts, and record counts in `data/raw/manifest.json`.
2. **Contracts and governance (`src/infrapulse/contracts.py`, `src/infrapulse/lineage.py`):** Enforces required CSV columns before Bronze landing (`SchemaDriftError`), validates provenance manifests with Pydantic v2, evaluates ADR-0002 DQ SLA gates, runs DuckDB SQL contract assertions, and emits `lineage_manifest.json`.
3. **Medallion warehouse (`src/infrapulse/warehouse.py`):** Executes transactional Bronze landing, 6-rule DQ gate, quarantine isolation, idempotent Silver upsert keyed by `global_id`, Gold star-schema builds, and `meta_pipeline_runs` / `meta_dq_runs` audit logging.
4. **Analytics engineering (`dbt/`) and exports (`src/infrapulse/export.py`):** Runs modular `dbt-duckdb` staging (`dbt_staging`) and mart (`dbt_marts`) SQL models with 21 generic and singular tests, then writes partitioned Parquet (`bronze/`, `silver/`, `gold/`), BI CSVs, column lineage JSON, and compact Gold JSON snapshots.
5. **Applied AI and evaluation (`src/infrapulse/triage.py`, `src/infrapulse/eval.py`):** Resolves the 64.5% generic DPWH work-type skew into 6 structural categories (`0.9802` macro F1 offline on 150 stratified real projects) and routes uncertain or high-risk contracts to `human_review_queue`.
6. **Serving (`src/infrapulse/api.py`, `web/`):** Exposes versioned FastAPI `/api/v1` endpoints with RFC 7807 errors and DuckDB read/write separation alongside the dual-theme static React + TypeScript + ECharts portfolio app.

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
