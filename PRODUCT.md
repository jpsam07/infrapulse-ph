# Product definition: InfraPulse PH

InfraPulse PH is an open-source data engineering, data quality, and evaluated applied-AI platform built on real, publicly licensed Philippine flood-control, geographic, and rainfall datasets.

## Problem

Public Philippine flood-control project records contain recurring quality defects that distort budget and risk analysis:

- Mixed date encodings across the same dataset (Unix epoch milliseconds, `MM/DD/YYYY`, and `YYYY-MM-DD`).
- Missing municipality values (`N/A` or blank) in 666 records of the Milestone 1 snapshot.
- Official geographic mismatches where a project's reported province belongs to a different Philippine Standard Geographic Code (PSGC) region (60 records in the Milestone 1 snapshot).
- Contract costs exceeding the Approved Budget for the Contract (ABC) in 770 records of the Milestone 1 snapshot.
- Inconsistent free-text project descriptions and typos that make structural work-type grouping unreliable without evaluated classification.

Analysts, civic researchers, and engineers need a reproducible, 100% free open-source warehouse that isolates invalid records, standardizes locations against official PSA PSGC codes, joins historical rainfall data, and pairs AI-assisted project triage with measurable evaluation and human review.

## Target personas

- **Data and analytics engineers:** Inspect medallion SQL modeling, data contracts, quarantine isolation, idempotent crash recovery, and cloud-to-OSS architecture equivalence.
- **Applied AI engineers:** Audit offline-reproducible evaluation harnesses, confusion matrices, confidence calibration, and human-in-the-loop escalation rules.
- **Civic analysts and policy researchers:** Explore flood-control spend by region, contractor concentration, rainfall correlation, and verifiable data-quality anomalies.
- **Hiring managers and staff reviewers:** Evaluate production engineering rigor, test discipline, documentation clarity, and transparent AI usage.

## Core value proposition

1. **Verifiable provenance:** Every raw download carries a SHA-256 hash, source URL, license, byte count, and record count in `data/raw/manifest.json`.
2. **Zero silent corruption:** Blocking defects route to quarantine before reaching Gold analytics; hygiene anomalies stay visible via explicit flags and `dq_findings`.
3. **Offline reproducibility:** Compact real-row fixtures allow full linting, unit testing, and AI evaluation with zero paid accounts or API keys.
4. **Zero-cost deployment:** The interactive portfolio app runs on static free hosting with full dataset filtering and no cold-start sleep.

## Core KPI definitions

| KPI | Definition | Source view / layer | Status |
|---|---|---|---|
| Regional total contract cost | Sum of `DECIMAL(18,2)` `contract_cost_php` across valid Silver projects per normalized `region_key` (`0.00 PHP` drift) | `dbt` `mart_regional_summary` / `obt_flood_control_serving` | Verified |
| National spend share (%) | Regional contract cost divided by total national contract cost across all regions | `dbt` `mart_regional_summary` | Verified |
| Budget variance (%) | `((contract_cost_php - abc_php) / abc_php) * 100` | `dbt` `obt_flood_control_serving` | Verified |
| Schedule variance (days) | `completion_date_actual - completion_date_original` in calendar days | `dbt` `obt_flood_control_serving` | Verified |
| PSGC mismatch rate (%) | Percentage of regional projects whose reported region conflicts with official PSA PSGC province mapping | `dbt` `mart_regional_summary` | Verified |
| Contractor concentration | Cumulative national spend share and Herfindahl-Hirschman Index (`HHI = 28.99` nationally; 4 local markets `>= 2,500`) | `dbt` `mart_contractor_concentration` | Verified |
| Ongoing contracts past their original due date | Ongoing flood-control contracts whose expiry date is before the reference date (`4,090` of `6,723` on `2025-10-27`, of which `3,127` are below 100% progress). Never called late, and never added to ledger KPIs | `dbt` `mart_contract_status_summary` | Verified |
| Rainfall vs spend | Annual regional precipitation (mm) and heavy rain days (`>= 50 mm`) joined to regional infrastructure year spend | `dbt` `mart_rainfall_vs_spend` | Verified |
| Severe delay risk (Classical ML) | PR-AUC `0.2083` (95% interval `0.1304` to `0.3158`) vs `0.0907` baseline, tested once on 2024 with `59` severe delays; `tau* = 0.04` chosen on 2023 | `src/infrapulse/ml_risk.py` | Verified |
| 3-tier work-type classification | Agreement with rule-derived labels: Tier 0 `0.9802`, Tier 1 `0.8825` 5-fold / `0.8706` holdout. Blind AI-labeled check: Tier 0 `89.3%` accuracy (95% interval `83.4%` to `93.3%`) | `eval/` + `triage.py` + `gold_verified_work_type_overrides` | Human label check pending |
| Full-corpus search | BM25 is the default (`Recall@5 = 1.00` on 15 queries); hybrid RRF (`0.7667`) and dense SVD-64 (`0.3333`) stay experimental | `src/infrapulse/search.py` | Verified |

## Non-goals

- **No paid infrastructure:** No AWS, GCP, Azure, Snowflake, Databricks, or paid LLM API is required to run, test, or deploy the platform.
- **No unverified claims of corruption:** Cost-over-ABC, PSGC mismatches, and contractor concentration are objective data-quality and statistical audit signals, not legal findings.
- **No live status feed:** Unfinished contracts come from one reviewed snapshot. The project does not contact the DPWH portal.
- **No synthetic core datasets:** Core warehouse and evaluation artifacts use real public Philippine datasets only.
- **No multi-tenant auth or write-heavy SaaS:** The platform targets analytical transparency, reproducible pipelines, and local/static portfolio review.
