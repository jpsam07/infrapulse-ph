# Cloud-to-FOSS Rosetta Stone and FinOps TCO

**Bottom line:** InfraPulse PH implements the full enterprise lakehouse, governance, observability, and applied-AI pattern using 100% OSI-approved FOSS components on open wire protocols. Running the same architecture on managed cloud services costs roughly **\$1,350 to \$4,450/month** even for a small production footprint, whereas InfraPulse PH runs for **\$0/month** in Tier 1 (embedded CI + GitHub Pages) and on a single laptop or **\$25 to \$60/month** VPS in Tier 2.

## Enterprise Cloud-to-FOSS Rosetta Stone

Every proprietary cloud SKU in modern data and AI architectures maps to a concrete Tier 1 (offline embedded) and Tier 2 (local Docker Compose parity) FOSS component in InfraPulse PH:

| Layer | Databricks / Snowflake | AWS | GCP | InfraPulse PH Tier 1 (Embedded, `$0`) | InfraPulse PH Tier 2 (Docker Compose FOSS) | Wire protocol / standard |
|---|---|---|---|---|---|---|
| Object storage | Cloud Object Store | Amazon S3 | Cloud Storage (GCS) | Local filesystem (`data/exports/`) | `SeaweedFS` (`Apache-2.0`) | S3 HTTP API |
| Open table format | Delta Lake / Iceberg | Glue Iceberg / S3 Tables | BigLake Iceberg | `delta-rs` (`Apache-2.0`) + Iceberg v2 export | `delta-rs` + `Apache XTable` + PySpark | Delta Log + Iceberg v2 |
| Ingestion & CDC | Lakeflow Connect / Fivetran | AWS DMS / AppFlow | Datastream | `dlt` (`Apache-2.0`) merge + 429 backoff + DLQ | `dlt` + Dagster incremental assets | JSON / Parquet / HTTP |
| Analytical compute | Databricks SQL / Snowflake WH | Redshift / Athena | BigQuery | Embedded `DuckDB` (`MIT`, `DECIMAL(18,2)`) | `DuckDB` + bounded `PySpark` (`Apache-2.0`) | ANSI SQL / Arrow |
| Transformations | dbt Cloud / DLT | AWS Glue | Dataform | `dbt-duckdb` (`46/46` tests, SCD2 + cumulative) | `dbt-duckdb` orchestrated by `Dagster` | SQL + YAML |
| Orchestration | Databricks Workflows | MWAA (Airflow) / Step Functions | Cloud Composer | GitHub Actions + `infrapulse run-template` | `Dagster` (`Apache-2.0`, `2018-2025` partitions) | Asset DAG / Python |
| Data contracts & DQ | Lakehouse Monitoring | Glue DQ / Deequ | Dataplex DQ | ODCS v3 YAML + Pydantic v2 + 6-rule DQ gate | ODCS v3 + `meta_dq_runs` SLA + chaos gates | ODCS v3 / SQL |
| Catalog & lineage | Unity Catalog / Purview | AWS Glue Catalog | Dataplex Catalog | Runtime `OpenLineage` v2 JSONL + `lineage.py` | `Unity Catalog OSS` + `Marquez` (`Apache-2.0`) | OpenLineage v2 / REST |
| Access & masking | Unity Catalog ABAC | Lake Formation | IAM + Policy Tags | `OPA` Rego policy tests (`policies/opa/`) | `OPA` server (`Apache-2.0`) | Rego / HTTP JSON |
| Infrastructure as Code | Terraform Cloud (BSL) | CloudFormation | Terraform (BSL) | `OpenTofu` HCL (`infra/opentofu/`, `MPL-2.0`) | `OpenTofu` provisioning `SeaweedFS` buckets | HCL / S3 API |
| OLTP & vector store | Postgres + Pinecone | RDS Postgres + OpenSearch | Cloud SQL + Vertex Vector | SQLAlchemy 2.0 + Alembic WAL SQLite + `search.py` | `PostgreSQL 17 + pgvector` HNSW (`PostgreSQL`) | SQL / `pgvector` HNSW |
| Feature store & MLops | Databricks Feature Store + MLflow | SageMaker Feature Store | Vertex Feature Store | Delta-pinned Parquet + offline MLflow JSONL | `MLflow OSS` (`Apache-2.0`) HTTP REST | Parquet + MLflow REST |
| API & telemetry | API Gateway + Datadog | Lambda + CloudWatch/X-Ray | Cloud Run + Cloud Trace | `FastAPI` `/api/v1` + OTel SDK + `/metrics` | `FastAPI` + `Prometheus` (`Apache-2.0`) | OpenAPI 3.1 / OTLP |
| BI & interactive EDA | Tableau / Power BI / Notebooks | QuickSight | Looker Studio / Colab | Static React + ECharts + Marimo WASM (`Pages`) | Same static bundle + live FastAPI backend | JSON / WebAssembly |

## FinOps TCO comparison (monthly estimate)

The table below compares a realistic small-team production deployment (~10k to 1M contracts, daily refreshes, HITL review API, vector search, governance UI, and public dashboard) across three operating models. Managed cloud prices reflect typical US-East / Asia-Pacific on-demand list ranges for minimal always-on or daily-scheduled tiers as of 2026.

| Cost category | Managed cloud (AWS/GCP + Databricks/Snowflake) | InfraPulse PH Tier 2 (Self-hosted 8 GB VPS) | InfraPulse PH Tier 1 (Embedded + GitHub Pages) |
|---|---|---|---|
| Analytical warehouse & SQL compute | \$300 to \$900 (min warehouse credits / SQL endpoints) | \$0 (DuckDB + local PySpark on VPS) | \$0 (DuckDB + `dbt-duckdb` in GitHub Actions) |
| Managed orchestration (Airflow / Dagster Cloud) | \$250 to \$600 (MWAA `mw1.small` / Cloud Composer) | \$0 (`Dagster` container in Compose) | \$0 (GitHub Actions free public-repo minutes) |
| OLTP + Vector database (RDS + Pinecone/OpenSearch) | \$180 to \$650 (RDS db.t4g + managed vector index) | \$0 (`PostgreSQL 17 + pgvector` container) | \$0 (WAL SQLite + deterministic vector index) |
| Governance, catalog, lineage & observability | \$250 to \$1,100 (Datadog/Purview/managed catalog) | \$0 (`Unity Catalog OSS` + `Marquez` + `OPA` + `Prometheus`) | \$0 (OpenLineage JSONL + Rego tests + OTel) |
| MLflow / Feature Store / AI API hosting | \$150 to \$500 (managed MLflow + container service) | \$0 (`MLflow OSS` + `FastAPI` containers) | \$0 (Delta-pinned Parquet + offline evals) |
| BI hosting & CDN (QuickSight / CloudFront / seats) | \$120 to \$450 (viewer seats + CDN) | \$0 (static bundle via Caddy/Nginx) | \$0 (GitHub Pages static React + Marimo WASM) |
| Compute VM & object storage | \$100 to \$250 (S3 + NAT Gateway + egress) | \$25 to \$60 (1x 4 vCPU / 8 GB RAM VPS + NVMe) | \$0 (repo fixtures + public APIs) |
| **Estimated monthly total** | **\$1,350 to \$4,450 / month** | **\$25 to \$60 / month** | **\$0 / month** |

## When to stay on Tier 1, upgrade to Tier 2, or move to managed cloud

- **Stay on Tier 1 (`$0/month`):** Datasets under ~50M rows, daily or hourly batch refresh, single-region civic or analytical portals, offline CI verification, and zero-login public transparency dashboards.
- **Upgrade to Tier 2 (`$25 to $60/month` self-hosted):** Multiple concurrent human reviewers writing to `human_review_queue` (`PostgreSQL` row locking), interactive `pgvector` HNSW search over 100k+ documents, visual `Dagster` backfills, `MLflow OSS` experiment UI, and `Marquez` / `Unity Catalog OSS` governance browsing.
- **Move to managed cloud (`$1,350+/month`):** Multi-terabyte tables exceeding single-node RAM, strict enterprise SLA/SOC2 compliance requiring managed KMS and multi-AZ failover, or 20+ concurrent analysts querying live ad-hoc SQL. Because InfraPulse PH targets S3, Delta/Iceberg, SQL, OpenLineage, and OTLP, moving to cloud is a configuration swap rather than a rewrite.

For implementation details, see [docs/ARCHITECTURE.md](ARCHITECTURE.md) and [docs/adr/README.md](adr/README.md).
