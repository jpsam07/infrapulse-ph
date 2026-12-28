# Phase 3 contracts, dbt, and KPIs

> Sources: InfraPulse PH DuckDB live warehouse verification, 2026-12-28
> Raw: [Phase 3 warehouse contracts, dbt tests, HHI, and real-row receipts](../../raw/warehouse/2026-12-28-phase3-contracts-dbt-hhi-receipts.md)
> Updated: 2026-12-28

## Overview

Phase 3 hardened the 9,855-project DuckDB warehouse (PHP 547.60B across 2018 to 2025) with `dbt-duckdb` SQL models (6 models, 21 tests), partitioned Parquet and BI CSV exports, column lineage (`lineage_manifest.json`), contractor concentration metrics (`national_hhi = 28.99`), and rainfall-vs-spend joins across 8 regional hubs.

## Contractor market concentration (HHI)

Across `v_kpi_contractor_concentration`, the national Herfindahl-Hirschman Index (`national_hhi`) is 28.99 on a 0 to 10,000 scale (anything below 1,500 indicates a fragmented national market). No single firm controls national flood-control spending:

1. LEGACY CONSTRUCTION CORPORATION (FORMERLY: LEGACY CONSTRUCTION): 115 projects, PHP 8.29B (1.51% share)
2. SUNWEST, INC. (FORMERLY: SUNWEST CONSTRUCTION & DEVELOPMENT CORPORATION): 67 projects, PHP 8.25B (1.51% share, 3.02% cumulative)
3. QM BUILDERS: 88 projects, PHP 6.96B (1.27% share, 4.29% cumulative)
4. ALPHA & OMEGA GEN. CONTRACTOR & DEVELOPMENT CORP.: 84 projects, PHP 5.74B (1.05% share, 5.34% cumulative)
5. ST. TIMOTHY CONSTRUCTION CORPORATION: 83 projects, PHP 5.47B (1.00% share, 6.34% cumulative)

## Rainfall vs spend across 8 regional hubs (2021 to 2024)

Joining `v_kpi_rainfall_vs_spend` over 4 years per hub reveals that highest rainfall does not automatically equal highest spend:

- Region III: 2,282 mm average annual rain, 3.5 average heavy rain days (>= 50 mm), PHP 97.30B spend.
- NCR: 2,249 mm average annual rain, 4.0 average heavy rain days, PHP 51.90B spend.
- Region V: 2,954 mm average annual rain, 5.8 average heavy rain days, PHP 49.61B spend.
- Region IV-A: 2,336 mm average annual rain, 3.0 average heavy rain days, PHP 39.83B spend.
- Region I: 2,479 mm average annual rain, 6.8 average heavy rain days, PHP 39.31B spend.
- Region VII: 2,847 mm average annual rain, 3.0 average heavy rain days, PHP 36.00B spend.
- Region IV-B: 2,598 mm average annual rain, 1.5 average heavy rain days, PHP 34.57B spend.
- Region XI: 3,666 mm average annual rain, 3.8 average heavy rain days, PHP 20.53B spend.

## Real trace contracts for walkthroughs

Two verified records from `silver_flood_projects` demonstrate how the DQ gate and triage rules work in plain terms:

- **PSGC mismatch (`24EE0036`):** Its project description places the work along Tulariquin River in Roxas, Palawan (Region IV-B), yet its raw `province_reported` column says `ISABELA` (which PSGC maps to Region II). Awarded cost is PHP 48,249,914.40 against an ABC of PHP 48,249,976.12.
- **High-value over-ABC (`23I00087`):** Along Tigbao River in Tacloban City, Leyte (Region VIII), this project carries the generic `Construction of Flood Mitigation Structure` label and an awarded cost of PHP 110,974,526.00 against an ABC of PHP 107,474,311.50 (`+3.26%` above budget ceiling).

## See also

- [Milestone 1 DQ baseline](milestone-1-dq-baseline.md)
- [Philippine flood-control primer](../domain/philippine-flood-control-primer.md)
- [Accepted architecture decisions and layers](../architecture/accepted-decisions-and-layers.md)
