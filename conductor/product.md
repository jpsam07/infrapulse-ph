# Product overview: InfraPulse PH

Authoritative product scope, personas, KPIs, and non-goals live in [PRODUCT.md](../PRODUCT.md). Module ownership lives in [CAPABILITY-MAP.md](../CAPABILITY-MAP.md).

InfraPulse PH is a 100% free, open-source data engineering, data quality, exploratory data storytelling, and evaluated applied-AI platform built on real public Philippine flood-control, geographic, and rainfall datasets.

## Problem

Public Philippine flood-control spreadsheets contain real defects that distort analysis: mixed date encodings (`MM/DD/YYYY`, Unix epoch milliseconds, and `YYYY-MM-DD`), 666 missing municipalities, 60 official PSA PSGC province-region conflicts, 770 contracts awarded above the legal Approved Budget for the Contract (`ABC`), and 6,352 contracts (`64.45%`) collapsed under one generic work-type label.

## Delivered platform surfaces

1. **Governed lakehouse and semantic truth (`src/infrapulse/`, `dbt/`):** SHA-256 provenance manifests, ODCS v3 YAML + Pydantic v2 contracts, `dlt` incremental merge, exact `DECIMAL(18,2)` DuckDB + zero-JVM `delta-rs` (`compact_and_vacuum()`) + Iceberg v2 export, `dbt-duckdb` Gold marts (`61/61` checks including `obt_flood_control_serving`, SCD2, cumulative awards, and `gold_verified_work_type_overrides`), and `infrapulse sync-feedback` Reverse ETL (`ADR-0013`).
2. **Applied DS, Classical ML, 3-tier NLP, and Hybrid Search (`stats.py`, `ml_risk.py`, `triage.py`, `search.py`, `api.py`):** Mix-rate decomposition, bootstrap CIs, FDR permutation tests, point-in-time Severe Delay Risk (`0.2083` vs `0.0907` PR-AUC, `tau* = 0.04` chosen on 2023, PSI/KS drift), honest 3-tier classification ladder (Heuristic / Supervised NLP / LLM), full-corpus `9,698`-contract hybrid search, and FastAPI `/api/v1` with OTel/Prometheus (`ADR-0014`).
3. **Geospatial civic ledger, BI, and Marimo WASM (`web/`, `notebooks/`, `docker-compose.yml`):** Static React + TypeScript + `Leaflet` + Apache ECharts app (`Story`, `Overview` + normalized regional choropleth, `Projects`, `Data Quality`, `ML & AI Lab`), browser-executed Marimo WASM `/notebook/`, and opt-in Tier 2 `Apache Superset` + `Dagster` + `PostgreSQL 17 + pgvector` + `MLflow OSS` + `Marquez`/`OPA`/`Prometheus`.

## Real public data sources

1. **BetterGov.PH Flood Control Projects CSV** (`bettergovph/bettergov`, MIT License; sourced from public DPWH records)
2. **PSA PSGC Open API** (`psgc.gitlab.io/api`, official Philippine Standard Geographic Code regions and provinces)
3. **Open-Meteo Historical Weather Archive API** (`archive-api.open-meteo.com`, CC BY 4.0, daily precipitation and temperature)
