# Accepted architecture decisions and layers

> Sources: InfraPulse PH ADR register (0001 to 0020), 2026-12-28 to 2027-01-01
> Raw: [Accepted architecture decisions (ADRs 0001 to 0005)](../../raw/architecture/2026-12-28-adrs-0001-to-0005-summary.md), [Phase 8 Story tab, ADR-0006, and WCAG 2.2 AA verification receipt](../../raw/product/2026-12-29-phase8-story-tab-and-wcag-audit.md), [Phase 9 interactive Marimo html-wasm notebook and ADR-0007 verification receipt](../../raw/product/2026-12-29-phase9-marimo-wasm-notebook.md), [Marimo WASM edit mode, single-source links, Vite dev routing, and legacy redirect verification receipt (v1.4.1)](../../raw/product/2026-12-29-marimo-edit-mode-links-and-redirect.md), [Marimo WASM run --show-code mode and 9 interactive Apache ECharts visuals verification receipt (v1.5.0)](../../raw/product/2026-12-29-marimo-run-show-code-and-interactive-charts.md), [Accepted architecture decisions (ADRs 0008 to 0012) receipt](../../raw/architecture/2026-12-31-adrs-0008-to-0012-summary.md), [Phase 10 lakehouse core and financial integrity verification receipt](../../raw/warehouse/2026-12-31-phase10-lakehouse-and-financial-integrity.md), [Production lifecycle overhaul verification receipt](../../raw/product/2026-12-31-production-lifecycle-overhaul-verification.md), [Audit corrections receipt](../../raw/applied-ai/2026-12-31-audit-corrections.md), [Production hardening receipt](../../raw/architecture/2027-01-01-production-hardening.md), [Hardcoded values audit](../../raw/architecture/2027-01-01-hardcoded-values-audit.md), [DPWH status source receipt](../../raw/datasets/2027-01-01-dpwh-status-source.md)
> Updated: 2027-01-01

## Overview

Twenty accepted Architecture Decision Records (ADRs 0001 to 0020) set InfraPulse PH's Two-Tier Execution Contract on a 100% free open-source stack from public dataset acquisition, zero-JVM Delta Lake storage, and governed `dbt` Gold semantic serving through leakage-free ML/NLP, Reverse ETL feedback, and static geospatial web serving.

## Accepted decisions

1. **ADR-0001 (SQL transformations and scheduling):** Uses `dbt-duckdb` for modular SQL transformations (`dbt_staging` views and `dbt_marts` tables) and GitHub Actions for scheduled orchestration instead of Airflow, Dagster, or paid dbt Cloud.
2. **ADR-0002 (Data contracts, Parquet exports, and SLA gates):** Uses Pydantic v2 contracts, DuckDB SQL assertions, partitioned Parquet exports under `data/exports/{bronze,silver,gold}/`, and run metadata in `meta_pipeline_runs` and `meta_dq_runs`. Blocking fail SLA thresholds trigger when `silver_rows < 1` or `quarantine_rate_pct > 5.0%`; non-blocking warn thresholds trigger when `psgc_region_province_mismatch > 2.0%` or `cost_exceeds_abc > 10.0%`.
3. **ADR-0003 (6-class AI triage and 4-trigger human review):** Maps generic DPWH descriptions into six classes (`floodwall_revetment`, `drainage_pumping`, `slope_protection`, `dredging_desilting`, `dike_levee`, `multi_scope_unclear`) evaluated on 150 stratified real projects (`eval/labeled_projects.jsonl`). Runs a zero-key deterministic baseline offline with optional Gemini, Ollama, or Anthropic adapters, and routes records to human review whenever confidence `< 0.80`, `has_psgc_region_mismatch`, `cost_exceeds_abc`, or `contract_cost_php >= 100,000,000` PHP.
4. **ADR-0004 (FastAPI `/api/v1` and DuckDB lock separation):** Serves versioned REST endpoints with RFC 7807 (`application/problem+json`) errors, a checked-in `docs/openapi.json` contract, and separate read-only vs serialized-write DuckDB connections.
5. **ADR-0005 (Static civic-ledger web app):** Hosts a React, TypeScript, Vite, Tailwind CSS, and Apache ECharts site free on GitHub Pages backed by compact Gold JSON snapshots (~1.2 MB gzipped). Its Phase 6 amendment removed the public API toggle from the header and added WCAG 2.2 AA Light/Dark themes, faceted ARIA comboboxes, and live ISO 4217 PHP currency inputs.
6. **ADR-0006 (Phased EDA storytelling and accessible sticky scrollytelling):** Exports deterministic DuckDB statistical receipts (`eda.json`) powering both the 6-chapter Marimo notebook and an opening `Story` tab (`StoryView.tsx`) using lightweight CSS `position: sticky`, `IntersectionObserver`, and Apache ECharts with `@media (prefers-reduced-motion: reduce)` support and zero scroll hijacking.
7. **ADR-0007 (Browser-executed Marimo `html-wasm` notebook):** Refactors `notebooks/01_flood_control_story.py` to pure Python stdlib plus `marimo` reading verified Gold JSON receipts (`eda.json`, `summary.json` with `top_contracts_by_region`, `eval.json`) with 9 interactive Apache ECharts `6.1.0` visuals (`render_echarts_card()`), builds clean WASM output into gitignored `web/public/notebook/` via `infrapulse export-notebook` (`--mode run --show-code --no-sandbox`, removing stray `CLAUDE.md`, adding `.nojekyll`), centralizes app links in `web/src/config/links.ts`, adds Vite dev middleware for `/notebook/` plus a 20-line redirect at `web/public/notebooks/flood-control-story.html`, pins `marimo` in `[dependency-groups].notebook`, and verifies live Pyodide interaction in Playwright.
8. **ADR-0008 (Zero-JVM Delta Lake, Apache XTable, and SeaweedFS S3):** Adopts `delta-rs` (`deltalake`) for Tier 1 ACID Delta Lake tables with Apache XTable / Iceberg v2 metadata export (zero Parquet duplication) and Apache-2.0 SeaweedFS for Tier 2 S3 storage.
9. **ADR-0009 (Exact `DECIMAL(18,2)`, AWAP, real-data SCD2, and cumulative marts):** Replaces binary `DOUBLE` monetary storage with exact `DECIMAL(18,2)` and centavo reconciliation, enforces AWAP atomic Gold staging swaps, and adds real-data SCD Type 2 plus sequential `2018` to `2025` cumulative contractor marts.
10. **ADR-0010 (Dagster Tier 2 orchestration and PySpark parity):** Keeps GitHub Actions for Tier 1 CI/Pages while adopting Dagster software-defined assets in Tier 2 and config-driven ETL templates with bounded local PySpark parity (`pytest -m spark`).
11. **ADR-0011 (SQLAlchemy 2.0 + PostgreSQL/pgvector and Hybrid Semantic Search):** Introduces `ReviewStore` and `SearchStore` protocols (embedded in Tier 1, Postgres + pgvector in Tier 2), Hybrid Semantic Search (BM25 + dense + RRF) with IR eval gates, and MLflow OSS snapshot lineage.
12. **ADR-0012 (FOSS governance plane):** Standardizes on ODCS YAML contracts, runtime OpenLineage + Marquez, OPA Rego policy-as-code tests, OpenTelemetry + Prometheus `/metrics`, and OpenTofu HCL.
13. **ADR-0013 (`dbt` Gold semantic serving and closed-loop Reverse ETL):** Establishes `dbt` Gold marts and `obt_flood_control_serving` (`61/61` checks, `0.00 PHP` drift) as the sole semantic serving source via `src/infrapulse/semantic.py`, adds `infrapulse sync-feedback` writing resolved human reviews to `gold_verified_work_type_overrides`, adds Delta `compact_and_vacuum()`, and right-sizes Tier 2 Compose (`Apache Superset` in `--profile lakehouse`, wired `--profile observability`).
14. **ADR-0014 (Applied DS, ML, NLP, and LLM separation):** Separates deterministic heuristics (`0.9802` agreement F1 with rule-derived labels), inferential statistics (`stats.py`), Classical Tabular ML (`ml_risk.py`, corrected to `0.2083` vs `0.0907` PR-AUC by `ADR-0015`), offline Supervised NLP (`0.8825` OOF / `0.8706` holdout), LLM escalation with prompt-injection guard, and full-corpus `9,698`-contract hybrid search evaluation.
15. **ADR-0015 (Point-in-time evaluation and BM25 default):** Chooses the threshold on 2023, uses only outcomes settled at scoring time, reports classifier scores as rule agreement, and makes BM25 the default search.
16. **ADR-0016 (One-day schedule tolerance):** Counts 0 and +1 day as on time and headlines delays over 30 days.
17. **ADR-0017 (Completion window and project grain):** States that the source lists only projects completed `2022-07-01` to `2025-05-30`, and calls rows projects (`9,855`) apart from contracts (`9,698`).
18. **ADR-0018 (API key):** Protects review, quarantine, LLM triage, and retraining endpoints with `X-API-Key`. The Docker image refuses them when no key is configured.
19. **ADR-0019 (Unused services removed):** Removes SeaweedFS, OpenTofu, and OPA because no application code used them. Replaces those parts of ADR-0008, ADR-0012, and ADR-0013.
20. **ADR-0020 (Original due dates of ongoing contracts):** Counts ongoing contracts past their original due date as of `2025-10-27`, never calls them late, and keeps them apart from the ledger.

Tier 2 secrets have no defaults. `tool/init_env.sh` writes random ones to `.env`, and Compose refuses to start without them.

## Six-layer stack

1. **Acquisition:** `src/infrapulse/fetch.py` writes SHA-256 `manifest.json`.
2. **Contracts and governance:** `src/infrapulse/contracts.py` and `src/infrapulse/lineage.py`.
3. **Medallion warehouse:** `src/infrapulse/warehouse.py` runs Bronze, DQ Gate, Quarantine, Silver, and Gold builds.
4. **Analytics engineering and exports:** `dbt/` (11 models, `61/61` checks) and `src/infrapulse/export.py`.
5. **Applied AI and evaluation:** `src/infrapulse/triage.py` and `src/infrapulse/eval.py`.
6. **Serving:** `src/infrapulse/api.py` and `web/`.

## See also

- [Phase 3 contracts, dbt, and KPIs](../warehouse/phase-3-contracts-dbt-and-kpis.md)
- [AI triage evaluation and FastAPI](../applied-ai/triage-eval-and-api.md)
- [Civic-ledger web application](../product/civic-ledger-web-app.md)
