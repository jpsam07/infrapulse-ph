# Portfolio case study and positioning playbook: InfraPulse PH

This document translates InfraPulse PH into a high-signal engineering case study and defines a reusable personal-brand standard for future technical repositories.

## Core philosophy: show receipts, not claims

Most portfolio repositories fail for one of two reasons: they rely on toy synthetic datasets with zero failure handling, or they bury strong engineering behind walls of jargon without explaining why anyone should care. InfraPulse PH follows a **Show Receipts, Not Claims** philosophy:

- **Every technical claim links to runnable proof:** Exact SQL views, passing tests, real-data counts (`9,855` contracts, `PHP 547.60B`, `770` over ABC, `60` PSGC mismatches, `0.9802` macro F1), and recorded ADRs.
- **Every reviewer gets a friction-free funnel:**
  - **30 seconds (Recruiter / Hiring Manager):** Branded hero banner, plain-English value statement, Light/Dark live UI screenshots, and concrete real-data outcomes.
  - **3 minutes (Tech Lead / Senior Engineer):** Custom end-to-end architecture visual, Cloud-to-OSS matrix, and one-command offline verification.
  - **30 minutes (Deep Technical Interviewer):** Full tradeoff analysis in [docs/WHY-AND-HOW.md](WHY-AND-HOW.md), 5 ADRs, dbt SQL models, FastAPI OpenAPI spec, and interactive Archify diagrams.

## Positioning summary

- **Category:** Verifiable open-source civic data platform and production-pattern data engineering reference implementation (not a generic dashboard wrapper).
- **Primary differentiator:** Combines full-stack data engineering (provenance, schema contracts, DuckDB medallion, quarantine, dbt, Parquet) with evaluated applied AI (150-row real stratified eval set, calibration, 4-trigger human review) and WCAG 2.2 AA product craft at `$0` infrastructure cost.

## Ready-to-use distribution collateral

### GitHub repository About section

- **Description:** `Open-source Philippine flood-control data warehouse (DuckDB + dbt), 6-rule DQ gate, evaluated 6-class AI triage, FastAPI, and dual-theme React/ECharts civic ledger over 9,855 real DPWH contracts (PHP 547.60B).`
- **Topics:** `data-engineering`, `duckdb`, `dbt`, `data-quality`, `applied-ai`, `fastapi`, `react`, `echarts`, `philippines`, `open-data`, `medallion-architecture`, `civic-tech`
- **Social preview image:** Upload `docs/assets/brand/social-preview.png` (`1280x640`) in GitHub Repository Settings.

### Resume bullet bank (metric-backed)

- Engineered **InfraPulse PH**, an end-to-end open-source medallion data platform (`DuckDB`, `dbt-duckdb`, `Pydantic v2`, `Parquet`) ingesting `9,855` real Philippine DPWH flood-control contracts (`PHP 547.60B`) and `11,688` Open-Meteo rainfall records with SHA-256 provenance, pre-Bronze schema-drift gating, and transactional idempotent crash recovery.
- Built a 6-rule Data Quality Gate and ADR-0002 SLA evaluator that isolates blocking defects into raw-JSON quarantine while surfacing `770` over-budget contracts, `666` missing municipalities, and `60` official PSA PSGC geographic mismatches across `21` automated `dbt` schema and singular tests.
- Designed an offline-reproducible applied-AI triage pipeline resolving a `64.5%` generic DPWH work-type label skew into 6 structural categories (`0.9802` macro F1 across `150` stratified real projects) with a 4-trigger human-in-the-loop escalation policy (`28.67%` routed to review) and a versioned FastAPI `/api/v1` service using RFC 7807 errors.
- Shipped a zero-cost, WCAG 2.2 AA dual-theme React, TypeScript, and Apache ECharts civic-ledger web app with deterministic faceted ARIA comboboxes, live ISO 4217 currency formatting, Playwright desktop/mobile E2E tests, and automated GitHub Actions CI/CD.

### LinkedIn launch post template

> Public infrastructure data is rarely clean enough for trustworthy analysis out of the box.
>
> I built **InfraPulse PH**, a 100% free open-source data engineering and applied-AI platform over `9,855` real Philippine DPWH flood-control contracts (`PHP 547.60B`), official PSA PSGC codes, and `11,688` Open-Meteo daily rainfall observations.
>
> What the pipeline surfaced on real public data:
> - `770` contracts awarded above their Approved Budget (`ABC`)
> - `60` official PSA PSGC region/province mismatches (such as Isabela reported under Region IV-B instead of Region II)
> - `666` blank or `N/A` municipalities
> - `64.5%` of contracts (`6,352`) dumped under one generic work-type label, resolved into 6 structural categories at `0.9802` macro F1 on a 150-row stratified real evaluation set with 4-trigger human-in-the-loop escalation
>
> Under the hood: SHA-256 provenance manifests, Pydantic v2 schema-drift contracts, transactional DuckDB Bronze/Silver/Gold + quarantine, `dbt-duckdb` (`21` tests), partitioned Parquet exports, FastAPI `/api/v1` (RFC 7807), and a dual-theme React + ECharts civic-ledger app with deterministic faceted search.
>
> Every engineering tradeoff, failure mode, and cloud-to-OSS mapping is documented in `docs/WHY-AND-HOW.md`. Explore the repo and live app here: `[Link]`

## Reusable 5-layer portfolio project standard (for future repos)

Apply this blueprint to every future project so each repository acts as both a real product and a system-design interview asset:

1. **Real problem and verifiable data:** Pick a real public dataset or genuine workflow problem; commit compact real-row fixtures so reviewers can run the entire test suite offline with zero keys.
2. **Production-pattern architecture and receipts:** Implement contracts, failure isolation, idempotency, automated tests, CI/CD, and ADRs explaining rejected options.
3. **Branded, accessible product UX:** Ship a custom logo mark, Light/Dark WCAG 2.2 AA theme tokens, crisp screenshots, Open Graph social preview cards, and zero debug clutter.
4. **Custom visual architecture and WH-defense guide:** Replace generic flowcharts with brand-matched custom SVGs and interactive HTML diagrams, backed by a dedicated `WHY-AND-HOW.md` answering developer, tech-lead, and hiring-manager questions honestly.
5. **Frictionless distribution:** Structure `README.md` for the 30-second / 3-minute / 30-minute reviewer funnel and publish live on zero-cost static hosting.
