# Getting started: Plain-English tutorial for InfraPulse PH

InfraPulse PH turns raw Philippine public flood-control spreadsheets into a verified, searchable civic ledger and analytical warehouse. Public Department of Public Works and Highways (DPWH) records list **9,855 flood-control projects**, completed from July 2022 to May 2025 under 9,698 contracts, worth **PHP 547.60 billion**. This tutorial explains the domain in plain English, traces one real contract from raw CSV to Gold serving, and walks you through running the platform locally in five minutes.

For quick one-sentence definitions of any acronym or statistical term, see [GLOSSARY.md](../GLOSSARY.md).

## What problem does this solve?

Typhoons and monsoon rains cause severe flooding across the Philippines every year. Citizens, engineers, and budget analysts need reliable answers to four questions:

1. **Are the raw public spreadsheets internally consistent?** Mixed date formats, blank municipalities, and wrong province-to-region labels quietly corrupt naive totals.
2. **What physical structures did taxpayers fund?** Nearly two-thirds of raw rows (`6,352` of `9,855`, or `64.45%`) share one vague label (`Construction of Flood Mitigation Structure`).
3. **Which contracts carry elevated delay or fiscal audit signals?** We want leakage-free risk scoring at award time, not hindsight bias.
4. **How does regional spending compare with rainfall and local contractor concentration?** National averages hide sharp local concentration and climate mismatches.

## The three public datasets

| Dataset | Plain-English meaning | Verified size | Why it is needed |
|---|---|---|---|
| **BetterGov.PH DPWH Flood-Control CSV** (MIT) | Public ledger of completed flood-control projects listing description, legal budget ceiling (`ABC`), awarded cost, dates, contractor, and reported location. | `9,855` projects, `9,698` contracts | Tracks awarded spending, schedule performance, contractors, and scope descriptions. |
| **PSA PSGC Open API** (Official PH code) | Official national address book from the Philippine Statistics Authority mapping every Region, Province, City/Municipality, and Barangay. | `17` regions, `81` provinces | Cross-checks reported locations to catch impossible region-and-province pairs. |
| **Open-Meteo Historical Weather Archive** (CC BY 4.0) | Daily historical rainfall across 8 Philippine regional hubs from `2021` to `2024`. | `11,688` daily rows | Compares multi-year regional spend against annual rain and PAGASA `>= 50 mm` heavy-rain days. |

## Six physical flood-control structures

InfraPulse PH classifies contract descriptions into six concrete physical categories:

1. **Revetment (`floodwall_revetment`):** Heavy stone, gabion, or concrete armor protecting a sloping riverbank against erosion.
2. **Floodwall (`floodwall_revetment`):** A vertical concrete wall along a river or coast in dense urban areas.
3. **Pumping station and drainage (`drainage_pumping`):** Underground drains, floodgates, and electric pumps that lift trapped rainwater over a floodwall.
4. **Slope protection (`slope_protection`):** Concrete facings, riprap walls, or sheet piles stabilizing steep banks against landslides.
5. **Dredging and desilting (`dredging_desilting`):** Removing accumulated mud, sand, and debris so a riverbed holds more floodwater.
6. **Dike or levee (`dike_levee`):** A wide earthen embankment built parallel to a river or coast to contain floodwater.

Contracts that combine multiple scopes or omit physical details receive `multi_scope_unclear` and route to human review.

## Four Philippine public-sector rules behind every badge

- **Approved Budget for the Contract (`ABC`):** Under Republic Act No. 9184 (continued in RA 12009), the `ABC` is the legal ceiling for a public works bid. InfraPulse PH finds **770 projects** above `ABC`: `509` rounding-only overages (`0.00%` rounded), `145` within `+1%`, and `116` above `+1%` (`PHP 6.07B`, topped by `22JA0038` at `+7.72%` and `23I00087` at `+3.26%`). Separately, `109` multi-component ContractIDs (like `23FA0034`) repeat one parent `ABC` across sub-rows.
- **PSA `PSGC` map conflict:** Checking every reported region against its province's official PSGC region flags **60 mismatches**.
- **PAGASA `50 mm` heavy-rain benchmark:** PAGASA issues a Yellow Weather Advisory at `50` to `100 mm` of 24-hour rainfall, which defines our heavy-rain day threshold (`>= 50 mm`).
- **Herfindahl-Hirschman Index (`HHI`):** Market concentration from `0` (competitive) to `10,000` (monopoly). Nationally, DPWH flood-control spending scores `28.99` (competitive), yet 4 provinces/cities with `>= 20` projects exceed `2,500` (`MUNTINLUPA CITY` `3,055.6`, `APAYAO` `2,834.0`, `IFUGAO` `2,570.1`, `LAS PIÑAS CITY` `2,530.8`).

## Trace one real contract: `24EE0036`

Following real DPWH contract **`24EE0036`** makes the entire pipeline concrete:

1. **Raw CSV arrival:** `24EE0036` describes `Construction of Flood Control Structure along Tulariquin River (RS), Roxas, Palawan`, reports `Region IV-B`, yet lists `Province = ISABELA` (`ROXAS (ISABELA)`, which sits in Region II). Inside the same row, `StartDate` is `05/20/2024`, `CompletionDateOriginal` is `1734652800000` (Unix milliseconds), and `CompletionDateActual` is `2024-12-11`.
2. **Contracts and Bronze landing (`fetch.py`, `contracts.py`, `warehouse.py`):** SHA-256 digests are recorded in `data/raw/manifest.json`, ODCS v3 / Pydantic v2 contracts verify column headers, and the raw row lands unchanged in `bronze_flood_projects`.
3. **7-rule Data Quality Gate (`warehouse.py`):** Blocking errors (missing IDs, negative money, inverted dates) go to `quarantine_projects`. Hygiene signals (`24EE0036`'s PSGC conflict) promote to Silver with `has_psgc_region_mismatch = true` and a `WARN` row in `dq_findings`, while all three dates normalize to ISO format (`-9` days schedule variance).
4. **Governed `dbt-duckdb` Gold marts (`dbt/`):** `fact_flood_projects` (1 row per project) stays separate from `fact_weather_daily` (1 row per region-day) so joining them never inflates Region III's 2024 spend by `366x` (`PHP 35.25B` vs `PHP 12.90T`). `obt_flood_control_serving` joins conformed dimensions and regional rollups into one flat serving table for BI, ML, and JSON exports.
5. **3-tier classification, ML risk, and Reverse ETL (`triage.py`, `ml_risk.py`, `sync-feedback`):** Because `24EE0036` has a generic title and a PSGC conflict, it routes to `human_review_queue`. Once a reviewer confirms or overrides its work type, `infrapulse sync-feedback` writes the verified label back into `gold_verified_work_type_overrides` and `eval/feedback_labels.jsonl`.

## Run InfraPulse PH locally in 5 minutes

### Step 1: Install dependencies and verify offline tests

```bash
uv sync
make verify
```

All linting (`ruff`), static typing (`mypy`), unit tests (`pytest`), documentation gates (`tool/check_docs.sh`), run 100% offline with zero API keys. OpenSpec checks also run if the optional `openspec` CLI is installed.

### Step 2: Build the live warehouse, dbt Gold marts, and exports

```bash
uv run infrapulse fetch
make full-refresh
uv run infrapulse eval --check-baseline eval/baseline.json
uv run infrapulse eval-ml --check-baseline eval/ml_baseline.json
uv run infrapulse eval-search --check-baseline eval/search_baseline.json
```

### Step 3: Open the web app and interactive Marimo notebook

```bash
uv run infrapulse export-notebook
cd web && npm install && npm run dev
```

Open `http://localhost:5173` for the civic ledger (`Story`, `Overview`, `Projects`, `Data Quality`, `ML & AI Lab`) and `http://localhost:5173/notebook/` for the browser-executed Marimo WASM notebook. The published copy is the [interactive Marimo notebook](https://jpsam07.github.io/infrapulse-ph/notebook/).

## Next steps

- Read the civic analytical findings in [docs/FINDINGS.md](FINDINGS.md).
- Explore the 5-stage system architecture and Cloud-to-FOSS cost comparison in [docs/ARCHITECTURE.md](ARCHITECTURE.md).
- Review statistical inference, leakage-free ML, and geospatial methodology in [docs/METHODOLOGY.md](METHODOLOGY.md).
- Inspect architectural tradeoffs and rejected options in [docs/DESIGN-TRADEOFFS.md](DESIGN-TRADEOFFS.md).
