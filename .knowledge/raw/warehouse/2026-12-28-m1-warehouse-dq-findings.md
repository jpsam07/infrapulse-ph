# Milestone 1 warehouse and data quality baseline findings

> Source: Local verification via `uv run infrapulse report` and DuckDB inspection of `data/warehouse/infrapulse.duckdb`
> Collected: 2026-12-28
> Published: 2026-12-28

## DuckDB table counts

- `bronze_flood_projects`: 9,855
- `bronze_psgc_regions`: 17
- `bronze_psgc_provinces`: 81
- `bronze_weather_daily`: 11,688
- `silver_flood_projects`: 9,855
- `quarantine_records`: 0 (on the real snapshot; blocking quarantine rules verified via synthetic dirty rows in `tests/test_milestone1.py`)
- `dq_findings`: 1,496
- `dim_location_psgc`: 111
- `dim_contractor`: 2,409
- `dim_date`: 1,607
- `fact_flood_projects`: 9,855
- `fact_weather_daily`: 11,688

## Data quality summary

- `[WARN] cost_exceeds_abc`: 770
- `[INFO] missing_municipality`: 666
- `[WARN] psgc_region_province_mismatch`: 60

## Sample real PSGC region/province mismatches

- `24EE0036`: Reported Region IV-B / ISABELA (PSGC: Region II)
- `24EE0020`: Reported Region IV-B / ISABELA (PSGC: Region II)
- `24EE0113`: Reported Region IV-B / ISABELA (PSGC: Region II)
- `24EE0017`: Reported Region IV-B / ISABELA (PSGC: Region II)
- `24EE0101`: Reported Region IV-B / RIZAL (PSGC: Region IV-A)

## Top 5 regions by flood-control spend

Total contract cost across all 9,855 projects: PHP 547,603,497,105.14
Infrastructure years covered: 2018 to 2025

1. Region III: 1,617 projects | PHP 98,005,511,253.16 (17.9% share) | 1 PSGC mismatch
2. NCR: 1,058 projects | PHP 52,663,634,350.38 (9.62% share) | 0 PSGC mismatches
3. Region V: 866 projects | PHP 49,973,685,894.59 (9.13% share) | 0 PSGC mismatches
4. Region IV-A: 829 projects | PHP 40,062,856,602.06 (7.32% share) | 0 PSGC mismatches
5. Region I: 851 projects | PHP 39,320,913,924.28 (7.18% share) | 0 PSGC mismatches

## Observed TypeofWork distribution

Distinct raw `TypeofWork` values: 18

Top 5 categories:
- Construction of Flood Mitigation Structure: 6,352
- Construction of Revetment: 747
- Construction of Slope Protection Structure: 739
- Construction of Drainage Structure: 679
- Rehabilitation / Major Repair of Flood Control Structure: 648
