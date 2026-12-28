# System architecture: InfraPulse PH

InfraPulse PH implements a production medallion lakehouse, declarative data-quality gate, modular dbt transformation layer, evaluated applied-AI triage pipeline, and static interactive portfolio web app on a 100% free open-source stack.

## End-to-end architecture

```mermaid
flowchart LR
    SRC["Public PH Datasets (BetterGov CSV, PSA PSGC, Open-Meteo)"] --> FETCH["infrapulse fetch (SHA-256 manifest.json)"]
    FETCH --> CONTRACT["Pydantic v2 Schema Drift & Manifest Contracts"]
    CONTRACT --> BRZ["DuckDB Bronze Landing + meta_pipeline_runs"]
    BRZ --> DQ["6-Rule DQ Gate + SLA Threshold Evaluator"]
    DQ -->|Blocking Errors| QRN["quarantine_records / quarantine_projects"]
    DQ -->|Valid Rows + Hygiene Flags| SLV["DuckDB Silver (Idempotent Upsert) + meta_dq_runs"]
    SLV --> DBT["dbt-duckdb Staging & Mart Models + Schema Tests"]
    SLV --> GLD["DuckDB Gold Star Schema & KPI Views"]
    GLD --> EXP["infrapulse export-bi (Partitioned Parquet, BI CSVs, lineage_manifest.json, Gold JSON)"]
    GLD --> API["FastAPI /api/v1 (Phase 4: KPIs, DQ, AI Triage, Review Queue)"]
    EXP --> WEB["Static React + ECharts Portfolio App on GitHub Pages (Phase 5)"]
```

*Alt text:* End-to-end data flow from public Philippine datasets through SHA-256 ingestion and Pydantic schema contracts into DuckDB Bronze, through a 6-rule DQ gate and SLA evaluator that routes invalid rows to quarantine and valid rows into Silver, feeding dbt-duckdb models, Gold star-schema views, BI Parquet/CSV/JSON exports, the FastAPI service, and the static portfolio web app.

## Layer boundaries

1. **Acquisition (`src/infrapulse/fetch.py`):** Downloads BetterGov.PH DPWH CSV, PSA PSGC regions/provinces JSON, and Open-Meteo daily archive JSON, recording SHA-256 digests, licenses, byte counts, and record counts in `data/raw/manifest.json`.
2. **Contracts and governance (`src/infrapulse/contracts.py`, `src/infrapulse/lineage.py`):** Enforces required CSV columns before Bronze landing (`SchemaDriftError`), validates provenance manifests with Pydantic v2, evaluates ADR-0002 DQ SLA gates, runs DuckDB SQL contract assertions, and emits `lineage_manifest.json`.
3. **Medallion warehouse (`src/infrapulse/warehouse.py`):** Executes transactional Bronze landing, 6-rule DQ gate, quarantine isolation, idempotent Silver upsert keyed by `global_id`, Gold star-schema builds, and `meta_pipeline_runs` / `meta_dq_runs` audit logging.
4. **Analytics engineering (`dbt/`):** Modular `dbt-duckdb` staging (`dbt_staging`) and mart (`dbt_marts`) SQL models with generic (`unique`, `not_null`, `relationships`) and singular data tests.
5. **Exports (`src/infrapulse/export.py`):** Writes partitioned Parquet (`bronze/`, `silver/`, `gold/`), BI CSVs, column lineage JSON, and compact Gold JSON snapshots for zero-cost static web hosting.

## Cloud-to-OSS equivalence matrix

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
