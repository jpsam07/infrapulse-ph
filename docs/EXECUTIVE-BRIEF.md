# Executive brief: InfraPulse PH

**Bottom line:** InfraPulse PH is a 100% free and open-source (FOSS) data engineering and applied-AI lakehouse that audits **9,855 real Philippine DPWH flood-control contracts** worth **PHP 547.60 billion** with **0.00 PHP centavo drift**, **0.9802 macro F1** AI triage, **1.00** Hybrid Semantic Search retrieval (`Recall@5`, `MRR`, `NDCG@5`), and **$0/month** operating cost on Tier 1.

## The business and civic problem

Public flood-control records in the Philippines span thousands of multi-million-peso contracts across regions, contractors, and fiscal years (`2018` to `2025`), yet raw public releases break standard analytics in three ways:

1. **Data quality and audit gaps:** Mixed date formats, missing municipalities (`666` rows), impossible region-to-province pairs (`60` PSA PSGC mismatches, such as `24EE0036` mapping Isabela to Region IV-B instead of Region II), and over-budget awards (`116` contracts exceeding Approved Budget for the Contract by more than `+1%`, plus `509` rounding-only rows).
2. **Label skew blocking structured analysis:** `6,352` of `9,855` contracts (`64.45%`) carry the catch-all label `Construction of Flood Mitigation Structure`, hiding whether funds built river revetments, drainage outfalls, pumping stations, or slope stabilization.
3. **Cloud cost and lock-in barriers:** Typical enterprise lakehouse architectures require paid cloud accounts (Databricks, Snowflake, AWS/GCP managed services) that cost hundreds to thousands of dollars per month and cannot run offline in CI.

## Two-tier 100% FOSS architecture

InfraPulse PH enforces a **Two-Tier Execution Contract** across 16 modular capabilities ([CAPABILITY-MAP.md](../CAPABILITY-MAP.md)) and 12 accepted architecture decision records ([docs/adr/README.md](adr/README.md)):

- **Tier 1 (Default core, `$0`, offline, `< 15s` CI):** Embedded DuckDB + `dbt-duckdb` (`46/46` checks) + ODCS v3 YAML data contracts + `dlt` incremental merge ingestion + exact `DECIMAL(18,2)` financial reconciliation + zero-JVM Delta Lake (`delta-rs`) and zero-duplication Iceberg v2 metadata export + AWAP atomic Gold publishing + SQLAlchemy 2.0/Alembic WAL SQLite OLTP stores + deterministic offline AI triage and Hybrid Semantic Search (`BM25` + dense embeddings + RRF) + Delta-pinned Parquet feature snapshots with offline MLflow JSONL receipts + runtime OpenLineage v2 + OPA Rego RBAC policies + OpenTofu HCL + OpenTelemetry/Prometheus telemetry + chaos recovery tests + static React/ECharts/Marimo WASM on GitHub Pages.
- **Tier 2 (Opt-in local production parity, Docker Compose):**
  - `--profile lakehouse` (~2.0 to 2.5 GB RAM): `SeaweedFS` (S3, `Apache-2.0`), `PostgreSQL 17 + pgvector` HNSW, `Dagster` (`2018` to `2025` partitioned backfills), `FastAPI` `/api/v1`, and `MLflow OSS`.
  - `--profile governance` (opt-in add-on): `Unity Catalog OSS` (`Apache-2.0`), `Marquez` (OpenLineage UI), `OPA` server, and `Prometheus`.
  - Bounded local PySpark batch (`MERGE INTO`) and Structured Streaming (`foreachBatch` + checkpoints) parity via `pytest -m spark` and CI `spark-parity` on Java 17.

## Verified outcomes and receipts

| Dimension | Verified metric | Verification source |
|---|---|---|
| Real public corpus | `9,855` DPWH contracts (`2018` to `2025`), `2,409` contractors, `PHP 547.60B` awarded | BetterGov.PH CSV (MIT), PSA PSGC, Open-Meteo (CC BY 4.0) |
| Financial integrity | `0.00` PHP drift (`563,276,984,063.20` PHP ABC; `547,603,497,105.14` PHP cost) | `DECIMAL(18,2)` Bronze = Silver + Quarantine (`CAP-11`) |
| Warehouse and dbt tests | `46/46` dbt build and tests (`9` models incl. SCD2 + `8,634`-row cumulative mart) | `uv run dbt build --project-dir dbt --profiles-dir dbt` |
| Applied-AI triage | `0.9802` macro F1, `0.1364` ECE, `28.67%` HITL escalation on `150` real projects | `uv run infrapulse eval --check-baseline eval/baseline.json` |
| Hybrid Semantic Search | `Recall@5 = 1.0`, `MRR = 1.0`, `NDCG@5 = 1.0` on `15` real DPWH queries | `uv run infrapulse eval-search` (`BM25` + dense + RRF) |
| Reliability and chaos | `42 passed, 2 deselected` offline Tier 1 tests in `< 15s` incl. AWAP rollback chaos | `uv run pytest -v` + `tests/test_chaos_recovery.py` |
| Static public product | Dual-theme WCAG 2.2 AA React/ECharts civic ledger + live Marimo WASM `/notebook/` | GitHub Pages (`$0/month`), `cd web && npm run build` |

## Governance, risk controls, and next steps

- **No silent corruption:** Schema drift (`SchemaDriftError`), DQ SLA violations, and AWAP audit failures halt publication and roll back cleanly while preserving prior valid Gold tables and emitting OpenLineage `FAIL` events.
- **No unverified AI guesses:** High-value, ambiguous, low-confidence, or over-budget contracts route automatically to `human_review_queue` with append-only `review_audit_log` tracking (`6,265` of `9,855` full-ledger contracts flagged for review rather than guessed).
- **Zero-cost cloud portability:** Every component uses standard open protocols (S3, Delta/Iceberg, SQL, OpenLineage, OTLP, OpenAPI 3.1, Rego), enabling direct migration to AWS, GCP, Azure, Databricks, or Snowflake when workload scale justifies managed spend.

For the 1-to-1 cloud mapping and monthly FinOps TCO math, see [docs/ROSETTA-STONE-FINOPS.md](ROSETTA-STONE-FINOPS.md). For a timed 3-minute live demo script, see [docs/LOOM-WALKTHROUGH.md](LOOM-WALKTHROUGH.md).
