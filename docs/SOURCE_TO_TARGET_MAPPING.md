# Source-to-target mapping

This document maps upstream raw fields into DuckDB Bronze, Silver, and Gold targets. The machine-readable companion manifest is generated at `data/exports/lineage_manifest.json` by `uv run infrapulse export-bi`.

## Bronze to Silver (`silver_flood_projects`)

| Source file and column | Bronze column | Silver column | Transformation and DQ rule |
|---|---|---|---|
| `bettergov_flood_control.csv` `GlobalID` | `global_id` | `global_id` | `TRIM`; blocking DQ gate rejects empty or duplicate values per batch |
| `bettergov_flood_control.csv` `ContractID` | `contract_id` | `contract_id` | `TRIM`; blocking DQ gate rejects empty values |
| `bettergov_flood_control.csv` `InfraYear` | `infra_year` | `infra_year` | Cast digits to `INTEGER`, else `NULL` |
| `bettergov_flood_control.csv` `FundingYear` | `funding_year` | `funding_year` | Cast digits to `INTEGER`, else `NULL` |
| `bettergov_flood_control.csv` `Region` | `region` | `region_reported`, `region_key` | `normalize_region_key()` canonical alias map (`NCR`, `CAR`, `Region I`..`Region XIII`, `BARMM`, `NIR`) |
| `bettergov_flood_control.csv` `Province` + `psgc_provinces.json` | `province`, `bronze_psgc_provinces.code` | `province_reported`, `province_key`, `psgc_province_code`, `psgc_expected_region_key`, `has_psgc_region_mismatch` | Uppercase alphanumeric province normalization joined to PSA PSGC; flags mismatch (`WARN`) when reported `region_key != psgc_expected_region_key` |
| `bettergov_flood_control.csv` `Municipality` | `municipality` | `municipality_clean`, `has_missing_municipality` | Flags blank or `N/A` (`INFO`) and stores empty string for clean grouping |
| `bettergov_flood_control.csv` `ProjectDescription`, `TypeofWork` | `project_description`, `type_of_work` | `project_description`, `type_of_work` | `TRIM`; raw inputs to Phase 4 6-class AI taxonomy |
| `bettergov_flood_control.csv` `Contractor` | `contractor` | `contractor_clean`, `is_joint_venture` | Whitespace collapse; `is_joint_venture = ('/' in contractor_clean)` |
| `bettergov_flood_control.csv` `ABC`, `ContractCost` | `abc_raw`, `contract_cost_raw` | `abc_php`, `contract_cost_php`, `budget_variance_pct` | Strip commas and peso sign; blocking DQ gate rejects `<= 0` or `NULL`; logs `cost_exceeds_abc` (`WARN`) when `contract_cost_php > abc_php` |
| `bettergov_flood_control.csv` `StartDate`, `CompletionDateOriginal`, `CompletionDateActual` | `start_date_raw`, `completion_date_original_raw`, `completion_date_actual_raw` | `start_date`, `completion_date_original`, `completion_date_actual`, `schedule_variance_days` | `parse_mixed_date()` handles `YYYY-MM-DD`, `MM/DD/YYYY`, and Unix epoch ms; blocking DQ gate rejects `completion_date_actual < start_date` |
| `bettergov_flood_control.csv` `Latitude`, `Longitude` | `latitude`, `longitude` | `latitude`, `longitude` | `parse_float()` nullable `DOUBLE` |

## Status source to Silver (`silver_contract_status`)

Only rows whose `infraType` is `Flood Control and Drainage` are loaded. Quarantined rows go to `quarantine_contract_status`.

| Source column in `dpwh_transparency_details.parquet` | Silver column | Transformation and DQ rule |
|---|---|---|
| `contractId` | `contract_id` | `TRIM`; quarantines empty and repeated values |
| `status` | `status` | Quarantines values outside the data contract's list |
| `region` | `region_key` | `normalize_region_key()` |
| `province` | `implementing_office` | Copied. Holds an office, not a province |
| `budget` | `contract_cost_php` | `DECIMAL(18,2)`; `0` becomes `NULL`, and quarantines an ongoing contract without a cost |
| `progress` | `progress_pct`, `is_reported_complete` | Quarantines values outside 0 to 100 |
| `startDate`, `completionDate`, `expiryDate` | `start_date`, `completion_date`, `expiry_date` | Quarantines dates before the start, and an ongoing contract without an expiry date |
| `expiryDate` and the contract's `reference_date` | `is_past_original_due_date` | Ongoing, and expired before the reference date |
| `contractId` in `silver_flood_projects` | `is_completed_in_ledger` | Ongoing here, but completed in the ledger |

## Silver to Gold star schema and dbt marts

| Target object | Grain | Upstream sources | Key derived metrics |
|---|---|---|---|
| `dim_location_psgc` | 1 row per PSGC province code or unmapped province key | `silver_flood_projects`, `bronze_psgc_provinces`, `bronze_psgc_regions` | Official region/province names and `island_group` |
| `dim_contractor` | 1 row per unique `contractor_clean` | `silver_flood_projects` | Deterministic surrogate `contractor_key` via `ROW_NUMBER()` |
| `dim_date` | 1 row per calendar `DATE` | `silver_flood_projects`, `bronze_weather_daily` | `year`, `quarter`, `month` |
| `fact_flood_projects` / `dbt_marts.fct_flood_projects` | 1 row per validated `global_id` | `silver_flood_projects`, `dim_contractor` | Foreign keys (`location_key`, `contractor_key`), cost/schedule variances, hygiene flags |
| `fact_weather_daily` | 1 row per `(region_key, weather_date)` | `bronze_weather_daily` | `weather_year`, `precipitation_mm`, `rain_mm`, `temp_max_c` |
| `v_kpi_regional_summary` / `dbt_marts.mart_regional_summary` | 1 row per `region_key` | `fact_flood_projects` | `total_contract_cost_php`, `national_spend_share_pct`, `psgc_mismatch_pct`, `spend_rank` |
| `v_kpi_contractor_concentration` / `dbt_marts.mart_contractor_concentration` | 1 row per `contractor_clean` | `fact_flood_projects`, `dim_contractor` | `spend_share_pct`, `cumulative_spend_pct`, `national_hhi` |
| `dbt_marts.fct_contract_status` | 1 row per `contract_id` in the status source | `silver_contract_status` | `is_past_due_and_unfinished` |
| `dbt_marts.mart_contract_status_summary` | 1 row per `(status, region_key)` | `fct_contract_status` | `contract_count`, `past_original_due_date_count`, `reported_complete_count` |
| `v_kpi_rainfall_vs_spend` / `dbt_marts.mart_rainfall_vs_spend` | 1 row per `(region_key, infra_year)` with weather coverage | `fact_flood_projects`, `fact_weather_daily` | `annual_precipitation_mm`, `heavy_rain_days` (`>= 50 mm`) |
