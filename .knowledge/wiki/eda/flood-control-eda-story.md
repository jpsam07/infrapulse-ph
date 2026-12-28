# Flood-control EDA data story

> Sources: InfraPulse PH Marimo EDA notebook (`notebooks/01_flood_control_story.py`), 2026-12-28
> Raw: [Exploratory Data Analysis (EDA) and data storytelling receipts](../../raw/eda/2026-12-28-eda-storytelling-findings.md)
> Updated: 2026-12-28

## Overview

The reactive Marimo notebook (`notebooks/01_flood_control_story.py`, exported to static HTML at `web/public/notebooks/flood-control-story.html`) guides readers through the raw public files before showing how each data-engineering and AI layer fixes concrete real-world defects.

## Two real trace contracts

- **Multi-defect row (`24EE0036`):** A single real record contains all three incompatible raw date formats (`StartDate` `05/20/2024`, `CompletionDateOriginal` `1734652800000`, `CompletionDateActual` `2024-12-11`), the generic `Construction of Flood Mitigation Structure` label, and a real location dropdown mix-up where a project in **Roxas, Palawan** (Region IV-B) was tagged as `Province: ISABELA` and `Municipality: ROXAS (ISABELA)`.
- **High-value over-ABC row (`23I00087`):** Along Tigbao River in Tacloban City, Leyte (Region VIII), this contract has `ABC` 107474311.5 and `ContractCost` 110974526 (`+3.26%` above the legal ABC ceiling) while carrying the catch-all work-type label, triggering multiple human-review escalation rules.

## The 366x join fan-out proof

On Region III contracts from 2024 (a leap year with 366 days), summing `fact_flood_projects` at its true project grain yields **524 rows** totaling **PHP 35.25 billion**. Joining those contracts directly to `fact_weather_daily` before aggregating rainfall produces **191,784 rows** totaling **PHP 12,901.84 billion** (PHP 12.90 trillion), inflating reported public spending by **366x**. This concrete proof explains why InfraPulse PH uses a dimensional Star Schema rather than One Big Table.

## See also

- [Philippine flood-control primer](../domain/philippine-flood-control-primer.md)
- [Phase 3 contracts, dbt, and KPIs](../warehouse/phase-3-contracts-dbt-and-kpis.md)
- [AI triage evaluation and FastAPI](../applied-ai/triage-eval-and-api.md)
