# Exploratory Data Analysis (EDA) and data storytelling receipts

> Source: Executed Marimo notebook notebooks/01_flood_control_story.py against data/raw/bettergov_flood_control.csv and data/warehouse/infrapulse.duckdb
> Collected: 2026-12-28
> Published: 2026-12-28

## Raw CSV multi-defect trace row (24EE0036)

One real DPWH record (ContractID 24EE0036, GlobalID 10ebced6-f95c-4190-bd69-e010457825a3) exhibits all three raw date encodings, the generic catch-all work-type label, and the Roxas Palawan vs Roxas Isabela geography bug simultaneously:

- StartDate: 05/20/2024 (MM/DD/YYYY)
- CompletionDateOriginal: 1734652800000 (Unix epoch milliseconds, resolving to 2024-12-20)
- CompletionDateActual: 2024-12-11 (YYYY-MM-DD)
- Region: Region IV-B
- Province: ISABELA
- Municipality: ROXAS (ISABELA)
- TypeofWork: Construction of Flood Mitigation Structure
- ProjectDescription: "Construction of Flood Control Structure along Tulariquin River (RS), Roxas, Palawan"
- ABC: 48249976.12
- ContractCost: 48249914.4

## High-value over-ABC trace row (23I00087)

- ContractID: 23I00087 (GlobalID 8e6399ea-3ec6-495a-b906-5a2af32ca86d)
- Region: Region VIII, Province: LEYTE, Municipality: TACLOBAN CITY (CAPITAL) (LEYTE)
- StartDate: 05/26/2023, CompletionDateOriginal: 1710806400000, CompletionDateActual: 2024-03-19
- ABC: 107474311.5, ContractCost: 110974526 (+3.26% above legal ABC ceiling)
- TypeofWork: Construction of Flood Mitigation Structure
- ProjectDescription: "Construction of Flood Control Structure, Tigbao River, Tacloban City, Leyte"

## Star schema vs One Big Table 366x fan-out proof (Region III, 2024 leap year)

- True star-schema spend from fact_flood_projects (Region III, infra_year 2024): 524 rows, PHP 35.25 billion.
- Naive One Big Table join (fact_flood_projects JOIN fact_weather_daily on region_key and year): 191,784 rows (524 x 366 daily weather rows), PHP 12,901.84 billion (PHP 12.90 trillion), inflating reported spend by 366x.

## Notebook artifacts

- Reactive Marimo Python notebook: notebooks/01_flood_control_story.py
- Static HTML export for zero-setup GitHub Pages browsing: web/public/notebooks/flood-control-story.html
