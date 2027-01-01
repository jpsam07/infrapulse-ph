# Knowledge Base Index

## domain

Verified Philippine public works, procurement law, PSGC geography, and PAGASA rainfall context.

| Article | Summary | Updated |
|---|---|---|
| [Philippine flood-control primer](domain/philippine-flood-control-primer.md) | RA 9184/12009 ABC ceiling, 6 DPWH structures, PSA PSGC hierarchy, and PAGASA 50 mm benchmark | 2026-12-28 |

## datasets

Verified schemas, licenses, and SHA-256 provenance for public Philippine datasets.

| Article | Summary | Updated |
|---|---|---|
| [Philippine public data sources](datasets/philippine-public-data-sources.md) | Verified Milestone 1 manifest, licenses, record counts, column schemas, source stability, rate limits, and the pinned source of unfinished contracts | 2027-01-01 |

## architecture

Accepted architecture decision records (ADRs) and six-layer system boundaries.

| Article | Summary | Updated |
|---|---|---|
| [Accepted architecture decisions and layers](architecture/accepted-decisions-and-layers.md) | ADRs 0001 to 0020, Two-Tier Execution Contract, dbt Gold semantic serving, Reverse ETL, ML/NLP/LLM separation | 2026-12-31 |
| [Phase 11 orchestration, governance, IaC, and PySpark parity](architecture/phase-11-orchestration-governance-and-spark.md) | Dagster assets, medallion ETL template, PySpark parity, OpenLineage, OTel/Prometheus, chaos suite, and the current Tier 2 state, and the automated weekly refresh | 2027-01-01 |

## warehouse

Verified DuckDB warehouse metrics, data-quality findings, dbt models, and KPI receipts.

| Article | Summary | Updated |
|---|---|---|
| [Milestone 1 DQ baseline](warehouse/milestone-1-dq-baseline.md) | Live table counts, 1,496 DQ findings, regional spend leaders, and TypeofWork skew | 2026-12-28 |
| [Phase 3 contracts, dbt, and KPIs](warehouse/phase-3-contracts-dbt-and-kpis.md) | Contractor HHI (28.99), 8-hub rainfall vs spend, dbt 6 models/21 tests, and real trace contracts | 2026-12-28 |
| [Phase 10 lakehouse core and financial integrity](warehouse/phase-10-lakehouse-and-financial-integrity.md) | ODCS YAML, DECIMAL(18,2) 0.00 PHP reconciliation, AWAP swap, dlt, delta-rs + Iceberg, SCD2, cumulative mart (46/46 dbt), and repeatable builds | 2027-01-01 |

## applied-ai

Verified 6-class AI triage evaluation metrics, Hybrid Semantic Search IR benchmarks, and FastAPI v1 surface.

| Article | Summary | Updated |
|---|---|---|
| [AI triage evaluation and FastAPI](applied-ai/triage-eval-and-api.md) | 0.9802 F1 agreement with rule-derived labels, 28.67% escalation, and `/api/v1` endpoints | 2026-12-28 |
| [Phase 12 Hybrid Semantic Search, pgvector OLTP, and Delta feature store](applied-ai/phase-12-hybrid-search-pgvector-and-features.md) | SQLAlchemy 2.0 + Alembic stores, BM25 + dense + RRF (scores superseded), Delta-pinned features + MLflow, `/api/v1/search/hybrid`, and web receipts | 2026-12-31 |
| [Production ML, inferential statistics, 3-tier NLP, and full-corpus search](applied-ai/production-ml-nlp-and-search.md) | Mix-rate decomposition, point-in-time delay ML (`0.2083` PR-AUC, `0.1304` to `0.3158`), rule-agreement scores, BM25 default search | 2026-12-31 |

## eda

Verified exploratory data analysis findings and concrete contract trace proofs.

| Article | Summary | Updated |
|---|---|---|
| [Flood-control EDA data story](eda/flood-control-eda-story.md) | Comprehensive EDA receipts: completion window, bimodal costs, ABC clustering, 109 multi-component contracts, delays, local HHI, full-ledger triage, and 366x fan-out | 2027-01-01 |

## product

Verified civic-ledger web app views, dual-theme accessibility, and visual architecture.

| Article | Summary | Updated |
|---|---|---|
| [Civic-ledger web application](product/civic-ledger-web-app.md) | Static React/Leaflet/ECharts 6-view app (`Story`, `Overview` + choropleth, `Projects`, `Unfinished`, `DQ`, `ML & AI Lab`), Marimo WASM, WCAG 2.2 AA | 2027-01-02 |
| [Phase 13 executive packaging, Archify diagrams, and vault sync](product/phase-13-executive-packaging-diagrams-and-vault.md) | Executive brief, Cloud-to-FOSS Rosetta Stone and FinOps TCO, 3-minute walkthrough, regenerated Archify HTML + 12 light/dark SVGs (zero Mermaid), and `tech-resources` Obsidian/Tufte sync | 2026-12-31 |
