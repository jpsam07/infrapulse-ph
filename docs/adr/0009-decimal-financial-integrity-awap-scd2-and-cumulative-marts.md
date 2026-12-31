# 0009: Enforce exact DECIMAL(18,2) financial arithmetic, AWAP swaps, real-data SCD2, and cumulative marts

Forensic inspection of `src/infrapulse/warehouse.py` and `src/infrapulse/lineage.py` confirmed that `abc_php` and `contract_cost_php` are parsed with binary floating-point `parse_float()` and stored as `DOUBLE`. On PHP 547.60B of public procurement records, IEEE 754 float accumulation introduces rounding drift and blocks centavo-exact financial reconciliation across medallion layers. In addition, the current Gold star schema overwrites dimensions in place, losing revision history when upstream records are corrected, and lacks a cumulative dimensional mart for multi-year contractor activity analysis.

We will supersede `DOUBLE` monetary storage with exact `DECIMAL(18, 2)` parsed via Python `Decimal` across Bronze, Silver, Quarantine, and Gold tables, enforce a centavo-exact reconciliation gate (`SUM(bronze_raw_php) == SUM(silver_valid_php) + SUM(quarantine_php)`), and wrap Gold publishing in an **Audit-Write-Audit-Publish (AWAP)** staging swap so failed post-write checks roll back before production pointers update. We will also add real-data **Slowly Changing Dimension Type 2 (SCD2)** models (`dim_contractor_scd2`, `dim_project_status_scd2`) driven by `ingestion_batch_ts` and `record_hash`, plus one sequential `infra_year` (`2018` to `2025`) **Cumulative dimensional table** (`cum_contractor_annual_awards`) using `Y-1 FULL OUTER JOIN Y` array and datelist-bitmask accumulation with zero synthetic rows.

## Considered options

- **Keep `DOUBLE` with approximate tolerance checks (`abs(diff) < 1.0`):** Avoids schema migration, but fails financial audit standards where centavo-exact conservation of public funds is required.
- **SCD Type 1 overwrites only:** Simpler SQL, but erases upstream agency corrections (such as correcting contract `24EE0036` from Isabela to Palawan) and prevents point-in-time historical audits.
- **Generate synthetic revision rows to test SCD2 and cumulative tables:** Faster to fabricate, but violates the project's strict real-public-data-only guardrail.

## Consequences

- Monetary columns in `warehouse.py`, `dbt/`, and ODCS YAML contracts use `DECIMAL(18, 2)` (serialized safely in JSON snapshots without precision loss).
- Failed reconciliation or DQ SLA checks abort the AWAP staging publish and leave the last valid Gold Delta snapshot intact.
- Offline tests verify SCD2 using a deterministic two-snapshot real-row revision fixture and verify cumulative bitmasks across real `2018` to `2025` `infra_year` partitions.
