# Data dictionary: InfraPulse PH

Canonical table, view, and column definitions for the DuckDB medallion warehouse (`data/warehouse/infrapulse.duckdb`).

## Core analytical tables

### `silver_flood_projects` (Grain: 1 row per unique `global_id`)

| Column | Type | Nullable | Description |
|---|---|---|---|
| `global_id` | `VARCHAR` (PK) | No | Unique upstream project record identifier |
| `batch_id` | `VARCHAR` | No | Batch that wrote the row. Taken from the download time, so the same files keep the same ID |
| `infra_year` | `INTEGER` | Yes | Infrastructure program year |
| `funding_year` | `INTEGER` | Yes | Appropriations funding year |
| `region_reported` | `VARCHAR` | No | Raw region string reported in BetterGov CSV |
| `region_key` | `VARCHAR` | No | Canonical normalized region key (`NCR`, `Region III`, etc.) |
| `province_reported` | `VARCHAR` | No | Raw province string reported in BetterGov CSV |
| `province_key` | `VARCHAR` | No | Normalized uppercase alphanumeric province key |
| `psgc_province_code` | `VARCHAR` | Yes | Official 9-digit PSA PSGC province code when matched |
| `psgc_expected_region_key` | `VARCHAR` | Yes | Official PSA PSGC region key for `psgc_province_code` |
| `has_psgc_region_mismatch` | `BOOLEAN` | No | True when `region_key` conflicts with `psgc_expected_region_key` |
| `municipality_clean` | `VARCHAR` | No | Cleaned municipality name (empty string when missing or `N/A`) |
| `has_missing_municipality` | `BOOLEAN` | No | True when source municipality was blank or `N/A` |
| `project_id` | `VARCHAR` | No | DPWH project identifier |
| `contract_id` | `VARCHAR` | No | DPWH awarded contract identifier |
| `project_description` | `VARCHAR` | No | Free-text project title and location description |
| `type_of_work` | `VARCHAR` | No | Raw DPWH work-type classification |
| `contractor_clean` | `VARCHAR` | No | Whitespace-normalized contractor name |
| `is_joint_venture` | `BOOLEAN` | No | True when `/` indicates a joint-venture contractor string |
| `abc_php` | `DOUBLE` | No | Approved Budget for the Contract in Philippine pesos (`> 0`) |
| `contract_cost_php` | `DOUBLE` | No | Awarded contract cost in Philippine pesos (`> 0`) |
| `budget_variance_pct` | `DOUBLE` | No | `((contract_cost_php - abc_php) / abc_php) * 100` |
| `start_date` | `DATE` | Yes | Parsed project start date |
| `completion_date_original` | `DATE` | Yes | Parsed original target completion date |
| `completion_date_actual` | `DATE` | Yes | Parsed actual completion date (`>= start_date` when both present) |
| `schedule_variance_days` | `INTEGER` | Yes | Calendar days between `completion_date_actual` and `completion_date_original` |
| `latitude` | `DOUBLE` | Yes | Project latitude in decimal degrees |
| `longitude` | `DOUBLE` | Yes | Project longitude in decimal degrees |

### `silver_contract_status` (Grain: 1 row per `contract_id`)

A separate source from the ledger. Never add its totals to `silver_flood_projects` ([ADR-0020](adr/0020-compare-ongoing-contracts-with-their-original-due-date.md)).

| Column | Type | Nullable | Description |
|---|---|---|---|
| `contract_id` | `VARCHAR` (PK) | No | DPWH contract ID |
| `batch_id` | `VARCHAR` | No | Batch that wrote the row |
| `status` | `VARCHAR` | No | `Completed`, `On-Going`, `For Procurement`, `Terminated`, or `Not Yet Started` |
| `description` | `VARCHAR` | Yes | Contract description from the source |
| `region_key` | `VARCHAR` | No | Normalized region, or `Central Office` |
| `implementing_office` | `VARCHAR` | Yes | DPWH office, such as `Pangasinan 3rd DEO` |
| `contractor` | `VARCHAR` | Yes | Contractor names from the source |
| `infra_year` | `INTEGER` | Yes | Infrastructure year |
| `contract_cost_php` | `DECIMAL(18,2)` | Yes | Contract cost. `NULL` when the source has `0` |
| `progress_pct` | `DOUBLE` | No | Reported progress, 0 to 100 |
| `start_date`, `completion_date` | `DATE` | Yes | Dates from the source |
| `expiry_date` | `DATE` | Yes | Original due date. Always set for ongoing contracts |
| `reference_date` | `DATE` | No | The date the records describe |
| `is_past_original_due_date` | `BOOLEAN` | No | Ongoing, and `expiry_date` is before `reference_date` |
| `is_reported_complete` | `BOOLEAN` | No | Ongoing at 100% progress |
| `is_completed_in_ledger` | `BOOLEAN` | No | Ongoing here, completed in the ledger |

`bronze_contract_status` holds the same contracts as published, and `quarantine_contract_status` holds rejected rows with their `rule_name`.

## Governance and metadata tables

### `meta_pipeline_runs` (Grain: 1 row per `run_id`)

| Column | Type | Description |
|---|---|---|
| `run_id` | `VARCHAR` (PK) | Unique pipeline execution identifier |
| `batch_id` | `VARCHAR` | Logical batch identifier |
| `started_at` | `TIMESTAMP` | UTC run start timestamp |
| `completed_at` | `TIMESTAMP` | UTC run completion or failure timestamp |
| `status` | `VARCHAR` | `RUNNING`, `SUCCEEDED`, or `FAILED` |
| `bronze_rows` | `INTEGER` | Rows landed in Bronze |
| `silver_rows` | `INTEGER` | Valid rows promoted to Silver in this batch |
| `quarantined_rows` | `INTEGER` | Rows isolated by blocking DQ rules |
| `sla_status` | `VARCHAR` | `PENDING`, `PASS`, `WARN`, or `FAIL` |
| `error_message` | `VARCHAR` | Exception or SLA violation detail when failed |

### `meta_dq_runs` (Grain: 1 row per `batch_id`)

| Column | Type | Description |
|---|---|---|
| `batch_id` | `VARCHAR` (PK) | Logical batch identifier |
| `evaluated_at` | `TIMESTAMP` | UTC SLA evaluation timestamp |
| `bronze_rows` | `INTEGER` | Total raw rows inspected |
| `silver_rows` | `INTEGER` | Valid rows promoted to Silver |
| `quarantined_rows` | `INTEGER` | Blocking rows routed to quarantine |
| `quarantine_rate_pct` | `DOUBLE` | `100 * quarantined_rows / bronze_rows` |
| `psgc_mismatch_count` | `INTEGER` | Silver rows with `has_psgc_region_mismatch` |
| `psgc_mismatch_pct` | `DOUBLE` | `100 * psgc_mismatch_count / silver_rows` |
| `missing_municipality_count` | `INTEGER` | Silver rows with `has_missing_municipality` |
| `cost_exceeds_abc_count` | `INTEGER` | Silver rows with `contract_cost_php > abc_php` |
| `cost_exceeds_abc_pct` | `DOUBLE` | `100 * cost_exceeds_abc_count / silver_rows` |
| `sla_status` | `VARCHAR` | `PASS`, `WARN`, or `FAIL` per ADR-0002 thresholds |
| `sla_messages_json` | `VARCHAR` | JSON object listing `violations` and `warnings` |

### `quarantine_projects` (View over `quarantine_records`)

| Column | Type | Description |
|---|---|---|
| `batch_id` | `VARCHAR` | Batch that isolated the record |
| `quarantined_at` | `TIMESTAMP` | UTC quarantine timestamp |
| `global_id` | `VARCHAR` | Source `GlobalID` (may be empty if missing) |
| `contract_id` | `VARCHAR` | Source `ContractID` (may be empty if missing) |
| `rule_name` | `VARCHAR` | Blocking rule triggered (`missing_primary_key`, `duplicate_global_id`, `invalid_cost`, `invalid_date_order`) |
| `reason` | `VARCHAR` | Plain-English explanation of the defect |
| `raw_payload` | `VARCHAR` | Full verbatim JSON copy of the rejected CSV row |

## Gold KPI views

- **`v_kpi_regional_summary`:** Regional project counts, total and average PHP contract costs, average budget and schedule variances, PSGC mismatch counts and rates, missing municipality counts, window-function `national_spend_share_pct`, and `spend_rank`.
- **`v_kpi_contractor_concentration`:** Per-contractor project count, total contract cost, `spend_share_pct`, `cumulative_spend_pct`, and `national_hhi` (Herfindahl-Hirschman Index from 0 to 10,000).
- **`v_kpi_rainfall_vs_spend`:** Annual regional precipitation (`mm`) and heavy-rain days (`>= 50 mm`) joined to regional infrastructure-year project count and contract cost.
