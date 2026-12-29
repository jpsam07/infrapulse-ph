# Capability map: InfraPulse PH

This document is the single source of truth for module ownership, dependency direction, delivery status, and build order.

## Module inventory

| ID | Module / path | Responsibility | Depends on | Status |
|---|---|---|---|---|
| `CAP-01` | `src/infrapulse/fetch.py` | Live acquisition of BetterGov DPWH CSV, PSA PSGC JSON, and Open-Meteo daily rainfall with SHA-256 `manifest.json` | None | Verified (M1) |
| `CAP-02` | `src/infrapulse/warehouse.py` | DuckDB Bronze, Silver, and Gold star schema, 6-rule DQ gate, quarantine isolation, and idempotent upsert | `CAP-01` | Verified (M1) |
| `CAP-03` | `src/infrapulse/cli.py` | CLI entrypoints (`fetch`, `build`, `report`, `export-bi`, `export-notebook`, `triage`, `eval`, `export-openapi`) | `CAP-01`, `CAP-02`, `CAP-10` | Verified (Phase 9) |
| `CAP-04` | `tool/` + `.knowledge/` + root docs | Repo harness, Karpathy LLM Wiki with end-of-session maintenance rule, beginner-first primer and interview docs (`docs/START-HERE.md`, `docs/WHY-AND-HOW.md`, `docs/INTERVIEW-PLAYBOOK.md`), doc/link/style gates, and branch promotion policy enforcement | None | Verified (Phase 7) |
| `CAP-05` | `src/infrapulse/contracts.py`, `lineage.py`, `eda.py`, `export.py` | Pydantic v2 contracts, DuckDB SQL assertions, `meta_dq_runs`, `meta_pipeline_runs`, deterministic statistical EDA report (`eda.json`), column lineage manifest, and BI Parquet/CSV/JSON exports | `CAP-01`, `CAP-02` | Verified (Phase 8) |
| `CAP-06` | `dbt/` (`dbt-duckdb`) + GitHub Actions schedule | Modular Silver/Gold SQL models, 21 schema/singular tests, lineage docs, and scheduled refresh workflow | `CAP-02`, `CAP-05` | Verified (Phase 3) |
| `CAP-07` | `src/infrapulse/triage.py`, `src/infrapulse/eval.py`, `eval/` | 6-class taxonomy, 150-row stratified real eval set, zero-key offline baseline + pluggable LLM adapter, 4-trigger human-review queue | `CAP-02`, `CAP-05` | Verified (Phase 4) |
| `CAP-08` | `src/infrapulse/api.py`, `docs/openapi.json` | Versioned FastAPI `/api/v1` service with RFC 7807 errors, OpenAPI export, and DuckDB read/write separation | `CAP-02`, `CAP-07` | Verified (Phase 4) |
| `CAP-09` | `web/`, `Dockerfile`, `.github/workflows/`, `docs/assets/` | Branded dual-theme React + TypeScript + ECharts app (opening 6-chapter accessible sticky `Story` tab, `StartHereBanner`, `TermExplainer` disclosures, faceted comboboxes, ISO 4217 currency inputs), `@axe-core/playwright` E2E + WCAG 2.2 AA audit, custom architecture visuals, Docker, and GitHub Pages deploy | `CAP-05`, `CAP-07`, `CAP-08`, `CAP-10` | Verified (Phase 8) |
| `CAP-10` | `notebooks/01_flood_control_story.py`, `src/infrapulse/notebook_export.py` | Pure-Python 6-chapter Marimo EDA storytelling notebook consuming Gold JSON receipts (`eda.json`, `summary.json`, `eval.json`) with 9 interactive Apache ECharts visuals, 5-contract trace proofs, live 4-trigger AI triage simulator, and browser-executed `html-wasm --mode run --show-code` export to gitignored `web/public/notebook/` (`ADR-0007`) | `CAP-05`, `CAP-07` | Verified (Phase 9) |

## Dependency DAG

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/diagrams/capability-dag-dark.svg">
  <img src="docs/assets/diagrams/capability-dag-light.svg" alt="Directed acyclic graph showing module dependencies from CAP-01 ingestion and CAP-02 medallion warehouse through contracts, dbt-duckdb, AI triage, FastAPI, and the static web app, governed by CAP-04 harness checks.">
</picture>

Upstream acquisition (`CAP-01`) and medallion storage (`CAP-02`) feed contracts, transformations, AI evaluation, APIs, and the web app without circular dependencies, while `CAP-04` enforces documentation and branch-promotion gates across every phase.

## Build order

1. **Phase 1 (Verified):** `CAP-04` harness, authoritative docs, `.knowledge/` wiki, and automated gate scripts.
2. **Phase 2 (Verified):** Architectural alignment, ADRs `0001` to `0005` in `docs/adr/`, `GLOSSARY.md`, and `DESIGN.md`.
3. **Phase 3 (Verified):** `CAP-05` and `CAP-06` data platform hardening, contracts, lineage, `dbt-duckdb` models, and BI exports.
4. **Phase 4 (Verified):** `CAP-07` and `CAP-08` evaluated AI triage, 150-row real eval set, human-review queue, and FastAPI service.
5. **Phase 5 (Verified):** `CAP-09` initial static portfolio data app, Playwright E2E and accessibility verification, Docker, and CI/CD.
6. **Phase 6 (Verified):** Brand identity, Light/Dark editorial design system, chart/search/currency UX hardening, custom SVG and interactive Archify diagrams, and WH-questions interview defense documentation.
7. **Phase 7 (Verified):** `CAP-10` reactive Marimo EDA storytelling notebook and static HTML export, mandatory end-of-session `.knowledge/` maintenance and Phases 2 to 7 backfill, beginner-first documentation (`docs/START-HERE.md`, `docs/INTERVIEW-PLAYBOOK.md`, 4-rung `docs/WHY-AND-HOW.md`, expanded `GLOSSARY.md`), and plain-English progressive-disclosure web UX (`StartHereBanner`, `TermExplainer`).
8. **Phase 8 (Verified):** Deep statistical EDA module (`src/infrapulse/eda.py` -> `eda.json`) with offline tests (`tests/test_phase8_eda.py`), shared 6-chapter narrative blueprint (`docs/EDA-STORY-BLUEPRINT.md`), upgraded 6-chapter Marimo notebook (`9` SVG charts), accessible sticky scrollytelling `Story` tab (`StoryView.tsx`) with deep links and `@axe-core/playwright` WCAG 2.2 AA zero-violation checks (`ADR-0006`), and synchronized downstream docs/walkthrough brief.
9. **Phase 9 (Verified):** Pure-Python Marimo notebook refactor reading Gold JSON receipts (`eda.json`, `summary.json` with `top_contracts_by_region`, `eval.json`) with 9 interactive Apache ECharts visuals (`render_echarts_card`), `src/infrapulse/notebook_export.py` and `infrapulse export-notebook` CLI (`html-wasm --mode run --show-code --no-sandbox` into gitignored `web/public/notebook/`), centralized `web/src/config/links.ts`, Vite dev middleware for `/notebook/`, legacy redirect stub at `web/public/notebooks/flood-control-story.html`, dedicated `[dependency-groups].notebook`, GitHub Pages + CI automation, and live Playwright `/notebook/` verification (`ADR-0007`).
