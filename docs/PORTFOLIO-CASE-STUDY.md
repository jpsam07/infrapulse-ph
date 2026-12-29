# Portfolio case study and positioning playbook: InfraPulse PH

This document translates InfraPulse PH into a high-signal engineering case study and defines a reusable personal-brand standard for future technical repositories.

## Core philosophy: show receipts, not claims

Most portfolio repositories fail for one of two reasons: they rely on toy synthetic datasets with zero failure handling, or they bury strong engineering behind walls of jargon without explaining why anyone should care. InfraPulse PH follows a **Show Receipts, Not Claims** philosophy:

- **Every technical claim links to runnable proof:** Exact SQL views, passing tests, real-data counts (`9,855` contracts, `PHP 547.60B`, `770` over ABC, `60` PSGC mismatches, `0.9802` macro F1), and recorded ADRs.
- **Every reviewer gets a friction-free funnel:**
  - **30 seconds (Recruiter / Hiring Manager):** Branded hero banner, plain-English value statement, Light/Dark live UI screenshots, and concrete real-data outcomes.
  - **3 minutes (Tech Lead / Senior Engineer):** Custom end-to-end architecture visual, Cloud-to-OSS matrix, and one-command offline verification.
  - **30 minutes (Deep Technical Interviewer):** Full tradeoff analysis in [docs/WHY-AND-HOW.md](WHY-AND-HOW.md), 7 ADRs (`0001` to `0007`), dbt SQL models, FastAPI OpenAPI spec, interactive Archify diagrams, [live browser-executed Marimo WASM notebook](https://jpsam07.github.io/infrapulse-ph/notebook/), and the 6-chapter EDA narrative in [EDA-STORY-BLUEPRINT.md](EDA-STORY-BLUEPRINT.md).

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
- Shipped a zero-cost, WCAG 2.2 AA dual-theme React, TypeScript, and Apache ECharts civic-ledger web app opening on an accessible 6-chapter sticky scrollytelling `Story` tab (`eda.json` + synchronized Marimo notebook), paired with deterministic faceted ARIA comboboxes, live ISO 4217 currency formatting, `@axe-core/playwright` desktop/mobile E2E checks, and automated GitHub Actions CI/CD.

### Compact 5-beat portfolio walkthrough script (3 to 5 minutes)

Use this verified, plain-English walkthrough during live screen-shares or recorded Loom demos:

1. **Beat 1 (Hook and coverage check, 0:00 to 0:45):** Open the app on the **Story** tab (`StoryView.tsx`). State the scope (`9,855` real DPWH contracts, `PHP 547.60B`, `2018-2025`) and show Chapter 1's bar chart: `92.9%` of rows sit in `2022-2024`, so marking `2018-2020` and `2025` as partial coverage stops readers from mistaking missing public reporting for budget cuts.
2. **Beat 2 (Where raw spreadsheets break, 0:45 to 1:45):** Jump to Chapter 2 and trace real contract `24EE0036` (three incompatible date formats in one row plus Roxas, Palawan logged under Isabela province). Toggle to the `366x join fan-out` chart showing how a naive daily-rainfall join inflates Region III's 2024 spend from `PHP 35.25B` to `PHP 12.90T`, explaining why the warehouse separates blocking Quarantine errors from non-blocking Silver audit flags.
3. **Beat 3 (Money, ceiling, and clock, 1:45 to 2:45):** Step through Chapters 3 and 4: median `PHP 48.99M` (IQR `PHP 60.80M`) with bimodal peaks (`25M-50M` and `75M-100M`), `770` over-ABC rows separated into `509` rounding vs `116` > `+1%` (`22JA0038` `+7.72%`, `23I00087` `+3.26%`), `109` multi-component packages (`23FA0034`), and `5,483` (`55.66%`) late completions stretching to `+1,628` days (`18EB0118`). Click **Filter Projects to Over ABC** to jump straight into the live table.
4. **Beat 4 (National vs local contrast and safe AI, 2:45 to 3:45):** Return to Chapters 5 and 6: national HHI `28.99` hides `4` locally concentrated provinces `>= 2,500` (`MUNTINLUPA CITY` `3,055.6`, `APAYAO` `2,834.0`), while Joint Ventures win `60%` larger median contracts (`PHP 77.16M` vs `PHP 48.25M`). Switch to the AI Triage view: `0.9802` Macro F1 on `150` real eval rows, and an honest `63.57%` (`6,265` of `9,855`) full-ledger escalation rate because `5,781` titles omit the physical structure.
5. **Beat 5 (Honest boundaries and reproducible close, 3:45 to 4:30):** Point to a `What this data cannot prove` callout and the Light/Dark theme toggle (`0` axe WCAG 2.2 AA violations on desktop and mobile), then close with one offline terminal receipt (`uv run pytest -v`) proving the entire platform runs with zero paid services or API keys.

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
