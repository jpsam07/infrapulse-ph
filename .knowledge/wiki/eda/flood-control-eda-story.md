# Flood-control EDA data story

> Sources: InfraPulse PH EDA profiling engine (`src/infrapulse/eda.py`) and Marimo EDA notebook (`notebooks/01_flood_control_story.py`), 2026-12-29
> Raw: [Exploratory Data Analysis (EDA) and data storytelling receipts](../../raw/eda/2026-12-28-eda-storytelling-findings.md); [Comprehensive Phase 8 statistical EDA audit receipts](../../raw/eda/2026-12-29-comprehensive-eda-audit.md); [Phase 9 interactive Marimo html-wasm notebook and ADR-0007 verification receipt](../../raw/product/2026-12-29-phase9-marimo-wasm-notebook.md); [Marimo WASM edit mode, single-source links, Vite dev routing, and legacy redirect verification receipt (v1.4.1)](../../raw/product/2026-12-29-marimo-edit-mode-links-and-redirect.md); [Marimo WASM run --show-code mode and 9 interactive Apache ECharts visuals verification receipt (v1.5.0)](../../raw/product/2026-12-29-marimo-run-show-code-and-interactive-charts.md); [Completion window and contract count receipt](../../raw/eda/2027-01-01-completion-window-and-contract-counts.md); [Current numbers and data dates receipt](../../raw/product/2027-01-01-current-numbers-and-data-dates.md)
> Updated: 2027-01-01

## Overview

The deterministic EDA engine (`src/infrapulse/eda.py`) exports verified statistical receipts (`eda.json`, alongside `summary.json` and `eval.json`) that power both the pure-Python browser-executed Marimo `html-wasm` notebook (`notebooks/01_flood_control_story.py`, built to `/notebook/` in `--mode run --show-code` with 9 interactive Apache ECharts visuals via `infrapulse export-notebook`, `ADR-0007`) and the in-app `Story` experience. Across `9,855` validated projects (`9,698` contracts, completed `2022-07-01` to `2025-05-30`, `2,409` contractor names, PHP `547.60B`), the audit exposes structural format errors, distribution skew, schedule delays, local market concentration, and honest data-coverage limits.

## Raw data formats, missingness, and PSGC mismatches

- **Systematic 3-format date mix:** In the latest Bronze batch (`9,855` rows), `start_date_raw` uses US `MM/DD/YYYY` on all `9,855` rows, `completion_date_original_raw` uses 13-digit Unix epoch milliseconds on `9,851` rows (`4` blank), and `completion_date_actual_raw` uses ISO `YYYY-MM-DD` on all `9,855` rows.
- **21-column Bronze missingness:** Only two raw columns carry missing or `N/A` values: `municipality` (`666` rows, `6.76%`) and `completion_date_original_raw` (`4` rows, `0.04%`).
- **PSGC mismatch breakdown (`60` total):** `26` conflicts stem from BARMM provinces reported under `Region IX` (`13`) or `Region X` (`13`), while `32` (corrected from `33`) are reported under `Region IV-B` pointing to provinces in other regions (including `Region XIII` `9`, `Region XI` `5`, `Region II` `4`, `Region IV-A` `4`), such as contract `24EE0036` (Roxas, Palawan tagged under `Province: ISABELA`).

## Financial distributions, ABC clustering, and multi-component packages

- **Bimodal, right-skewed costs:** Contract sizes span PHP `1.15` million to `289.5` million (`median` `48.99` million, `mean` `55.57` million, `5% trimmed mean` `52.56` million, `IQR` `60.8` million, `MAD` `28.21` million). Spending piles up in two brackets: `25M-50M` (`3,365` contracts, `34.15%`, PHP `143.76B`) and `75M-100M` (`2,295` contracts, `23.29%`, PHP `211.11B`).
- **Tight clustering at the legal ABC ceiling:** Median budget variance is `-0.01%`, and `1,777` contracts (`18.03%`) match `ABC` to the exact centavo. Of the `770` over-ABC rows (`7.81%`), `509` are near-zero centavo/rounding overages (`0.00%` rounded), `145` lie between `0.005%` and `+1%`, and `116` exceed `ABC` by more than `+1%` (`1.18%`, PHP `6.07B`), led by `22JA0038` (`+7.72%`), `22JA0040` (`+4.48%`), and `23I00087` (`+3.26%`, PHP `110.97M` vs `107.47M` ABC).
- **Multi-component packages explain deep negative variance:** `109` ContractIDs span multiple sub-project rows that repeat one parent `ABC`. For `23FA0034` (Albay, Region V), three sub-rows (`PHP 2.94M`, `PHP 19.30M`, `PHP 96.50M`) sum to the exact parent `ABC` of `PHP 118.74M`, making the smallest sub-row (`Rehabilitation of Baybay Seawall, Malinao, Albay`) read `-97.52%` without representing a deep price discount.

## Schedule delays, coverage bias, coordinates, and market structure

- **Schedule variance (`9,851` dated rows, `ADR-0016`):** `1,214` projects (`12.32%`) finished `2` or more days late and `911` (`9.25%`) more than `30` days late (`291` over 180 days). `4,455` are on time, including `4,269` dated exactly `+1` day; `4,182` (`42.45%`) finished early (`median = 1.0` day, `mean = -10.3` days, range `-327` to `1628` days). The four longest delays (`18EB0118` at `+1,628` days, `18EB0112`, `18EB0114`, `18EB0117`) all started `2018-04-20` in Occidental Mindoro.
- **Completion window (`ADR-0017`):** The source lists only projects completed from `2022-07-01` to `2025-05-30`. `135` were due before it opened and `127` of those were more than 30 days late; without them the rate is `8.07%`, not `9.25%`. Years `2018` (`7` rows), `2019` (`3`), `2020` (`36`), and `2025` (`35`) are therefore thin, while `2022` (`3,334`), `2023` (`3,466`), and `2024` (`2,354`) hold the main ledger. `9,852` contracts share identical `infra_year` and `funding_year`.
- **Coordinates:** All `9,855` rows fall inside the Philippines bounding box (`lat` `5.767601` to `20.455773`, `lon` `117.061736` to `126.569467`), though up to `10` contracts share one exact site reference pin (`9.56847, 123.3206` in Cebu).
- **Joint ventures and local vs national HHI:** Joint ventures (`1,347` contracts, PHP `105.93B`, `19.34%` of spend) have a median size of PHP `77.16M` versus PHP `48.25M` for solo contractors (`8,508` contracts, PHP `441.68B`). Nationally HHI is `28.99` (fragmented), yet four provinces/cities with `>= 20` projects exceed the `2,500` highly concentrated line: `MUNTINLUPA CITY` (`3055.6`), `APAYAO` (`2834.0`), `IFUGAO` (`2570.1`), and `LAS PIÑAS CITY` (`2530.8`), alongside large moderately concentrated provinces `ABRA` (`2399.6`, `105` projects, PHP `7.65B`) and `BUKIDNON` (`1939.2`, `110` projects, PHP `7.7B`).

## Full-ledger AI triage and the 366x join fan-out proof

- **Full-ledger triage (`9,855` rows):** Because `6,352` rows (`64.45%`) share one vague raw label, `5,781` contracts (`58.66%`, PHP `337.69B`) route conservatively to `multi_scope_unclear` at `< 80%` confidence. Combined with `770` over-ABC, `599` high-value (`>= PHP 100M`), and `60` PSGC mismatches, `6,265` contracts (`63.57%`) escalate to human review while `3,590` (`36.43%`) auto-approve into concrete structures (`1,392` floodwall/revetment, `1,235` drainage/pumping, `925` slope protection, `404` dike/levee, `118` dredging/desilting).
- **366x join fan-out proof:** On Region III contracts from `2024` (a leap year with `366` days), summing `fact_flood_projects` yields `524` rows totaling PHP `35.25` billion, whereas naively joining to `fact_weather_daily` produces `191,784` rows totaling PHP `12,901.84` billion (inflated `366x`).

## See also

- [Philippine flood-control primer](../domain/philippine-flood-control-primer.md)
- [Phase 3 contracts, dbt, and KPIs](../warehouse/phase-3-contracts-dbt-and-kpis.md)
- [AI triage evaluation and FastAPI](../applied-ai/triage-eval-and-api.md)
