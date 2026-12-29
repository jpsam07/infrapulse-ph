# Product overview: InfraPulse PH

Authoritative product scope, personas, KPIs, and non-goals live in [PRODUCT.md](../PRODUCT.md). Module ownership lives in [CAPABILITY-MAP.md](../CAPABILITY-MAP.md).

InfraPulse PH is a 100% free, open-source data engineering, data quality, exploratory data storytelling, and evaluated applied-AI platform built on real public Philippine flood-control, geographic, and rainfall datasets.

## Problem

Public Philippine flood-control spreadsheets contain real defects that distort analysis: mixed date encodings (`MM/DD/YYYY`, Unix epoch milliseconds, and `YYYY-MM-DD`), 666 missing municipalities, 60 official PSA PSGC province-region conflicts, 770 contracts awarded above the legal Approved Budget for the Contract (`ABC`), and 6,352 contracts (`64.5%`) collapsed under one generic work-type label.

## Delivered platform surfaces

1. **Medallion warehouse and contracts (`src/infrapulse/`, `dbt/`):** SHA-256 provenance manifests, Bronze/Silver/Gold DuckDB star schema, 6-rule DQ gate with quarantine isolation, Pydantic v2 contracts, SQL assertions, `dbt-duckdb` models with 21 tests, and Parquet/CSV/JSON exports.
2. **Evaluated applied AI and API (`triage.py`, `eval.py`, `api.py`):** 6-class structure taxonomy evaluated on 150 hand-labeled real contracts (`0.9802` Macro F1), 4-trigger human-review queue, and FastAPI `/api/v1` with RFC 7807 errors.
3. **Interactive civic-ledger web app and EDA story (`web/`, `notebooks/`):** Static React + TypeScript + ECharts app with Light/Dark WCAG 2.2 AA themes, browser-executed Marimo `html-wasm` (`--mode run --show-code`) EDA notebook at `/notebook/` with 9 interactive Apache ECharts visuals (`notebooks/01_flood_control_story.py`, with legacy redirect and Vite dev routing), and phased plain-English scrollytelling backed by verified Gold JSON receipts (`ADR-0006`, `ADR-0007`).

## Real public data sources

1. **BetterGov.PH Flood Control Projects CSV** (`bettergovph/bettergov`, MIT License; sourced from public DPWH records)
2. **PSA PSGC Open API** (`psgc.gitlab.io/api`, official Philippine Standard Geographic Code regions and provinces)
3. **Open-Meteo Historical Weather Archive API** (`archive-api.open-meteo.com`, CC BY 4.0, daily precipitation and temperature)
