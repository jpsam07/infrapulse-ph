# InfraPulse PH

**Philippine Public Flood-Control Infrastructure Warehouse, Data Quality Gate, and Evaluated AI Triage Platform**

InfraPulse PH is a 100% original data engineering and applied-AI platform built on real, publicly licensed Philippine open datasets. It ingests messy public flood-control project records from BetterGov.PH (DPWH), validates and standardizes locations against official Philippine Standard Geographic Code (PSA PSGC) tables, joins daily historical rainfall from Open-Meteo, isolates broken rows in a quarantine table, and publishes star-schema KPI views in DuckDB.

## Real Public Data Sources & Licenses

1. **BetterGov.PH Flood Control Projects CSV** (`bettergovph/bettergov`, MIT License; sourced from public DPWH / `sumbongsapangulo.ph` records)
2. **PSA PSGC Regions & Provinces API** (`psgc.gitlab.io/api`, official Philippine Standard Geographic Code)
3. **Open-Meteo Historical Weather Archive API** (`archive-api.open-meteo.com`, CC BY 4.0)

## Architecture (Milestone 1 Live)

```mermaid
flowchart LR
    RAW["Real Public Data (BetterGov CSV, PSA PSGC, Open-Meteo)"] --> BRZ["Bronze Layer (DuckDB Raw Landing + Batch ID)"]
    BRZ --> DQ["6-Rule Data Quality Gate"]
    DQ -->|Blocking Errors| QRN["Quarantine Table (Zero Bad Rows in Gold)"]
    DQ -->|Valid Rows + Hygiene Flags| SLV["Silver Layer (Normalized Dates, PSGC Codes, Idempotent Upsert)"]
    SLV --> GLD["Gold Star Schema (Dims, Facts, Window-Function KPI Views)"]
```

*Alt text:* Flow from real Philippine public datasets into DuckDB Bronze landing tables, through a 6-rule Data Quality Gate that isolates invalid records into a Quarantine table while promoting cleaned, PSGC-standardized records into an idempotent Silver layer and Gold star-schema KPI views.

## Quick Start

```sh
uv sync
uv run ruff check src tests
uv run pytest -v
uv run infrapulse fetch
uv run infrapulse build
uv run infrapulse report
```

## Roadmap

- **Milestone 1 (Complete):** Live real-data ingestion with SHA-256 manifest, DuckDB Bronze/Silver/Gold star schema, 6-rule Data Quality Gate + quarantine, idempotent crash-and-rerun recovery tests.
- **Milestone 2 (Next):** Evaluated AI project classification & anomaly triage (150-row hand-labeled real eval set, offline stub + Claude/Gemini adapter, human-review queue) + FastAPI service.
- **Milestone 3 (Planned):** BI CSV/Parquet exports, static KPI report, `docs/BRD-FRD.md`, `docs/SOURCE_TO_TARGET_MAPPING.md`, `docs/RUNBOOK.md`, `Dockerfile`, and GitHub Actions CI.

## How I Used AI

Scaffolded and iterated with AI coding assistance under human review. Every SQL query, data-quality rule, date parser, and idempotent crash-recovery test was verified locally against real downloaded records with `uv run ruff check` and `uv run pytest`.
