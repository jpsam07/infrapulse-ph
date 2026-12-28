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
| Regional total contract cost | Sum of `contract_cost_php` across valid Silver projects per normalized `region_key` | `v_kpi_regional_summary` | Verified (M1) |
| National spend share (%) | Regional contract cost divided by total national contract cost across all regions | `v_kpi_regional_summary` | Verified (M1) |
| Budget variance (%) | `((contract_cost_php - abc_php) / abc_php) * 100` | `fact_flood_projects` | Verified (M1) |
| Schedule variance (days) | `completion_date_actual - completion_date_original` in calendar days | `fact_flood_projects` | Verified (M1) |
| PSGC mismatch rate (%) | Percentage of regional projects whose reported region conflicts with official PSA PSGC province mapping | `v_kpi_regional_summary` | Verified (M1) |
| Contractor concentration | Cumulative national spend share and Herfindahl-Hirschman Index (HHI) across normalized contractors | `v_kpi_contractor_concentration` | Verified (Phase 3) |
| Rainfall vs spend | Annual regional precipitation (mm) and heavy rain days (`>= 50 mm`) joined to regional infrastructure year spend | `v_kpi_rainfall_vs_spend` | Verified (M1) |
| AI triage quality | Macro F1 (`0.9802`), weighted F1, per-class precision/recall, ECE, and human-review escalation rate (`28.67%`) on a 150-row stratified real dataset | `eval/` + `triage.py` | Verified (Phase 4) |

## Non-goals

- **No paid infrastructure:** No AWS, GCP, Azure, Snowflake, Databricks, or paid LLM API is required to run, test, or deploy the platform.
- **No unverified claims of corruption:** Cost-over-ABC, PSGC mismatches, and contractor concentration are objective data-quality and statistical audit signals, not legal findings.
- **No synthetic core datasets:** Core warehouse and evaluation artifacts use real public Philippine datasets only.
- **No multi-tenant auth or write-heavy SaaS:** The platform targets analytical transparency, reproducible pipelines, and local/static portfolio review.
