# Architecture decision records

Architecture decision records (ADRs) capture *why* hard-to-reverse technical and product choices were made. Code remains the source of truth for *what* the system does.

## When to add an ADR

Create an ADR only when all three criteria hold:

1. **Hard to reverse:** Changing direction later carries meaningful rework.
2. **Surprising without context:** A future reader would ask why this path was chosen.
3. **Real tradeoff:** Genuine alternatives existed and were evaluated.

## Naming and format

- Files live in `docs/adr/` with sequential four-digit prefixes: `0001-short-slug.md`, `0002-short-slug.md`.
- Keep each ADR concise: context, decision, and rationale in 1 to 3 short paragraphs, plus optional **Considered options** and **Consequences** sections when non-obvious.
- When a decision is superseded, write a new ADR referencing the old option under **Considered options** and remove or mark the superseded ADR clearly.

## Decision index

| ID | Title | Status | Date |
|---|---|---|---|
| [0001](0001-dbt-duckdb-and-github-actions-orchestration.md) | Use dbt-duckdb for SQL transformations and GitHub Actions for scheduled orchestration | Accepted | 2026-12-28 |
| [0002](0002-pydantic-contracts-parquet-lakehouse-and-dq-sla.md) | Use Pydantic v2 contracts, DuckDB SQL assertions, partitioned Parquet exports, and DQ SLA gates | Accepted | 2026-12-28 |
| [0003](0003-six-class-flood-taxonomy-and-hitl-escalation.md) | Adopt a 6-class flood-control taxonomy, 150-row real eval set, and 4-trigger human-review escalation | Accepted | 2026-12-28 |
| [0004](0004-fastapi-v1-rfc7807-and-duckdb-rw-separation.md) | Expose versioned FastAPI /api/v1 endpoints with RFC 7807 errors and DuckDB read/write separation | Accepted | 2026-12-28 |
| [0005](0005-static-react-echarts-and-compact-gold-json.md) | Build a static React + TypeScript + ECharts portfolio app backed by compact Gold JSON snapshots | Accepted | 2026-12-28 |
| [0006](0006-phased-eda-storytelling-and-accessible-scrollytelling.md) | Adopt a phased EDA storytelling architecture with accessible sticky scrollytelling | Accepted | 2026-12-29 |
| [0007](0007-interactive-marimo-wasm-notebook-architecture.md) | Adopt browser-executed Marimo html-wasm notebook backed by Gold JSON snapshots | Accepted | 2026-12-29 |
| [0008](0008-delta-rs-xtable-and-seaweedfs-lakehouse.md) | Adopt zero-JVM Delta Lake (delta-rs), Apache XTable Iceberg export, and SeaweedFS S3 | Accepted | 2026-12-31 |
| [0009](0009-decimal-financial-integrity-awap-scd2-and-cumulative-marts.md) | Enforce exact DECIMAL(18,2) financial arithmetic, AWAP swaps, real-data SCD2, and cumulative marts | Accepted | 2026-12-31 |
| [0010](0010-dagster-tier2-orchestration-and-pyspark-parity.md) | Adopt Dagster for Tier 2 orchestration and config-driven ETL templates with PySpark parity | Accepted | 2026-12-31 |
| [0011](0011-sqlalchemy-postgres-pgvector-oltp-and-hybrid-search.md) | Adopt SQLAlchemy 2.0 and PostgreSQL + pgvector for concurrent HITL state and Hybrid Semantic Search | Accepted | 2026-12-31 |
| [0012](0012-openlineage-odcs-unity-catalog-opa-and-opentofu-governance.md) | Adopt OpenLineage, ODCS YAML, Unity Catalog OSS, OPA, and OpenTofu as the FOSS governance plane | Accepted | 2026-12-31 |
| [0013](0013-dbt-gold-semantic-serving-and-closed-loop-feedback.md) | Unify serving on dbt Gold marts, close the HITL Reverse ETL loop, and right-size Tier 2 | Accepted | 2026-12-31 |
| [0014](0014-applied-ds-ml-nlp-llm-separation-and-honest-evals.md) | Separate heuristics, classical tabular ML, supervised NLP, and LLM escalation with honest evals | Accepted | 2026-12-31 |
| [0015](0015-point-in-time-evaluation-and-bm25-default.md) | Evaluate with point-in-time data, name rule agreement plainly, and default to BM25 | Accepted | 2026-12-31 |
| [0016](0016-one-day-schedule-tolerance.md) | Count a one-day schedule variance as on time | Accepted | 2027-01-01 |
| [0017](0017-completion-window-and-project-grain.md) | State the completion window and count rows as projects | Accepted | 2027-01-01 |
| [0018](0018-api-key-for-protected-endpoints.md) | Protect writes and costly endpoints with one API key | Accepted | 2027-01-01 |
| [0019](0019-remove-seaweedfs-opentofu-and-opa.md) | Remove SeaweedFS, OpenTofu, and OPA from Tier 2 | Accepted | 2027-01-01 |
| [0020](0020-compare-ongoing-contracts-with-their-original-due-date.md) | Compare ongoing contracts with their original due date | Accepted | 2027-01-01 |
