# Milestone 1 DQ baseline

> Sources: InfraPulse PH Milestone 1 DuckDB audit, 2026-12-28
> Raw: [Milestone 1 warehouse and data quality baseline findings](../../raw/warehouse/2026-12-28-m1-warehouse-dq-findings.md)
> Updated: 2026-12-28

## Overview

The verified Milestone 1 DuckDB warehouse holds 9,855 flood-control projects spanning infrastructure years 2018 to 2025 with a combined contract cost of PHP 547,603,497,105.14. Zero rows triggered blocking quarantine on the live snapshot, while 1,496 non-blocking hygiene findings were logged across three anomaly classes.

## Warehouse table footprint

- **Bronze and Silver projects:** 9,855 rows in `bronze_flood_projects`, `silver_flood_projects`, and `fact_flood_projects`.
- **Dimensions:** 111 rows in `dim_location_psgc`, 2,409 rows in `dim_contractor`, and 1,607 rows in `dim_date`.
- **Weather:** 11,688 rows in `bronze_weather_daily` and `fact_weather_daily`.
- **Quality tables:** 0 rows in `quarantine_records` on the live snapshot and 1,496 rows in `dq_findings`.

## Data quality findings

- `cost_exceeds_abc` (`WARN`): 770 records where contract cost exceeds ABC.
- `missing_municipality` (`INFO`): 666 records with blank or `N/A` municipality values.
- `psgc_region_province_mismatch` (`WARN`): 60 records where the reported region conflicts with official PSA PSGC province mapping (for example, `24EE0036` and `24EE0020` report Region IV-B / ISABELA where PSGC maps Isabela to Region II, and `24EE0101` reports Region IV-B / RIZAL where PSGC maps Rizal to Region IV-A).

## Spend concentration and work-type skew

Top 5 regions by flood-control contract cost:

1. Region III: 1,617 projects, PHP 98,005,511,253.16 (17.9% share)
2. NCR: 1,058 projects, PHP 52,663,634,350.38 (9.62% share)
3. Region V: 866 projects, PHP 49,973,685,894.59 (9.13% share)
4. Region IV-A: 829 projects, PHP 40,062,856,602.06 (7.32% share)
5. Region I: 851 projects, PHP 39,320,913,924.28 (7.18% share)

Across 18 distinct raw `TypeofWork` labels, a single generic label (Construction of Flood Mitigation Structure) accounts for 6,352 records, followed by Construction of Revetment (747), Construction of Slope Protection Structure (739), Construction of Drainage Structure (679), and Rehabilitation / Major Repair of Flood Control Structure (648). This label skew motivates the Phase 4 evaluated AI classification taxonomy.

## See also

- [Philippine public data sources](../datasets/philippine-public-data-sources.md)
