# Phase 3 warehouse contracts, dbt tests, HHI, and real-row receipts

> Source: Local DuckDB warehouse query against data/warehouse/infrapulse.duckdb and docs/BRD-FRD.md
> Collected: 2026-12-28
> Published: 2026-12-28

## Verified live DuckDB metrics (9,855 projects, 2018 to 2025, PHP 547.60B)

- Total Silver projects: 9,855 rows, total contract cost PHP 547.60B, spanning infra_year 2018 to 2025.
- dbt-duckdb build: 6 modular SQL models across dbt_staging and dbt_marts with 21 automated generic and singular tests passing offline.
- BI exports: Partitioned Bronze/Silver/Gold Parquet, 5 BI CSVs, lineage_manifest.json, and compact web JSON snapshots (summary.json, projects.json, dq.json).

## Contractor concentration (v_kpi_contractor_concentration)

- National Herfindahl-Hirschman Index (national_hhi): 28.99 (on a 0 to 10,000 scale; < 1,500 indicates a fragmented market).
- Top 5 contractors by awarded contract value:
  1. LEGACY CONSTRUCTION CORPORATION (FORMERLY: LEGACY CONSTRUCTION): 115 projects, PHP 8.29B, 1.51% share, 1.51% cumulative.
  2. SUNWEST, INC. (FORMERLY: SUNWEST CONSTRUCTION & DEVELOPMENT CORPORATION): 67 projects, PHP 8.25B, 1.51% share, 3.02% cumulative.
  3. QM BUILDERS: 88 projects, PHP 6.96B, 1.27% share, 4.29% cumulative.
  4. ALPHA & OMEGA GEN. CONTRACTOR & DEVELOPMENT CORP.: 84 projects, PHP 5.74B, 1.05% share, 5.34% cumulative.
  5. ST. TIMOTHY CONSTRUCTION CORPORATION: 83 projects, PHP 5.47B, 1.00% share, 6.34% cumulative.

## Rainfall vs spend across 8 Open-Meteo regional hubs (2021 to 2024, v_kpi_rainfall_vs_spend)

- Region III: 4 years, 2,282 mm avg annual rain, 3.5 avg heavy rain days (>= 50 mm), PHP 97.30B spend.
- NCR: 4 years, 2,249 mm avg annual rain, 4.0 avg heavy rain days, PHP 51.90B spend.
- Region V: 4 years, 2,954 mm avg annual rain, 5.8 avg heavy rain days, PHP 49.61B spend.
- Region IV-A: 4 years, 2,336 mm avg annual rain, 3.0 avg heavy rain days, PHP 39.83B spend.
- Region I: 4 years, 2,479 mm avg annual rain, 6.8 avg heavy rain days, PHP 39.31B spend.
- Region VII: 4 years, 2,847 mm avg annual rain, 3.0 avg heavy rain days, PHP 36.00B spend.
- Region IV-B: 4 years, 2,598 mm avg annual rain, 1.5 avg heavy rain days, PHP 34.57B spend.
- Region XI: 4 years, 3,666 mm avg annual rain, 3.8 avg heavy rain days, PHP 20.53B spend.

## Concrete trace contracts from silver_flood_projects

- PSGC mismatch example: contract_id 24EE0036 (global_id 10ebced6-f95c-4190-bd69-e010457825a3), region_reported Region IV-B, province_reported ISABELA (PSGC maps ISABELA to Region II), abc_php 48,249,976.12, contract_cost_php 48,249,914.40, description "Construction of Flood Control Structure along Tulariquin River (RS), Roxas, Palawan".
- High-value over-ABC example: contract_id 23I00087 (global_id 8e6399ea-3ec6-495a-b906-5a2af32ca86d), Region VIII, LEYTE, abc_php 107,474,311.50, contract_cost_php 110,974,526.00 (budget_variance_pct +3.26%), type_of_work "Construction of Flood Mitigation Structure", description "Construction of Flood Control Structure, Tigbao River, Tacloban City, Leyte".
