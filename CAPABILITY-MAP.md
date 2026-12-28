# Capability map: InfraPulse PH

This document is the single source of truth for module ownership, dependency direction, delivery status, and build order.

## Module inventory

| ID | Module / path | Responsibility | Depends on | Status |
|---|---|---|---|---|
| `CAP-01` | `src/infrapulse/fetch.py` | Live acquisition of BetterGov DPWH CSV, PSA PSGC JSON, and Open-Meteo daily rainfall with SHA-256 `manifest.json` | None | Verified (M1) |
| `CAP-02` | `src/infrapulse/warehouse.py` | DuckDB Bronze, Silver, and Gold star schema, 6-rule DQ gate, quarantine isolation, and idempotent upsert | `CAP-01` | Verified (M1) |
| `CAP-03` | `src/infrapulse/cli.py` | CLI entrypoints (`fetch`, `build`, `report`, and planned `export-bi`, `triage`, `eval`) | `CAP-01`, `CAP-02` | Verified (M1) |
| `CAP-04` | `tool/` + `.knowledge/` + root docs | Repo harness, Karpathy LLM Wiki, doc/link/style gates, and branch promotion policy enforcement | None | Verified (Phase 1) |
| `CAP-05` | `src/infrapulse/contracts.py`, `lineage.py`, `export.py` | Pydantic v2 contracts, DuckDB SQL assertions, `meta_dq_runs`, `meta_pipeline_runs`, column lineage manifest, and BI Parquet/CSV/JSON exports | `CAP-01`, `CAP-02` | Verified (Phase 3) |
| `CAP-06` | `dbt/` (`dbt-duckdb`) + GitHub Actions schedule | Modular Silver/Gold SQL models, 21 schema/singular tests, lineage docs, and scheduled refresh workflow | `CAP-02`, `CAP-05` | Verified (Phase 3) |
| `CAP-07` | `src/infrapulse/triage.py`, `src/infrapulse/eval.py`, `eval/` | 6-class taxonomy, 150-row stratified real eval set, zero-key offline baseline + pluggable LLM adapter, 4-trigger human-review queue | `CAP-02`, `CAP-05` | Built & verified (Phase 4) |
| `CAP-08` | `src/infrapulse/api.py`, `docs/openapi.json` | Versioned FastAPI `/api/v1` service with RFC 7807 errors, OpenAPI export, and DuckDB read/write separation | `CAP-02`, `CAP-07` | Built & verified (Phase 4) |
| `CAP-09` | Static React + TypeScript + ECharts app + CI/Docker | Civic-ledger portfolio data app (compact Gold JSON + live API toggle), Playwright E2E + WCAG 2.2 AA audit, Docker, and GitHub Pages deploy | `CAP-05`, `CAP-07`, `CAP-08` | Approved (ADR-0005) |

## Dependency DAG

```mermaid
flowchart TD
    CAP01["CAP-01: Ingestion & SHA-256 Manifest"] --> CAP02["CAP-02: DuckDB Medallion & DQ Gate"]
    CAP02 --> CAP03["CAP-03: CLI Entrypoints"]
    CAP02 --> CAP05["CAP-05: Data Contracts, Lineage & BI Exports"]
    CAP05 --> CAP06["CAP-06: SQL Transformation & Orchestration"]
    CAP05 --> CAP07["CAP-07: Evaluated AI Triage & Review Queue"]
    CAP07 --> CAP08["CAP-08: FastAPI Service"]
    CAP05 --> CAP09["CAP-09: Interactive Portfolio Data App & Ops"]
    CAP07 --> CAP09
    CAP08 --> CAP09
    CAP04["CAP-04: Harness, Wiki & Policy Gates"] -.-> CAP02
```

*Alt text:* Directed acyclic graph showing data flowing from ingestion (`CAP-01`) into the DuckDB medallion warehouse (`CAP-02`), feeding the CLI (`CAP-03`), data contracts and exports (`CAP-05`), transformation/orchestration (`CAP-06`), evaluated AI triage (`CAP-07`), FastAPI service (`CAP-08`), and the interactive portfolio web app (`CAP-09`), with the repo harness (`CAP-04`) governing quality gates.

## Build order

1. **Phase 1 (Current):** `CAP-04` harness, authoritative docs, `.knowledge/` wiki, and automated gate scripts.
2. **Phase 2:** Architectural alignment via `/grill-with-docs`, ADRs in `docs/adr/`, and `DESIGN.md`.
3. **Phase 3:** `CAP-05` and `CAP-06` data platform hardening, contracts, lineage, and BI exports.
4. **Phase 4:** `CAP-07` and `CAP-08` evaluated AI triage, 150-row real eval set, human review queue, and FastAPI service.
5. **Phase 5:** `CAP-09` interactive portfolio web app, Playwright E2E and accessibility verification, Docker, CI/CD, and release polish.
