# Civic analytical findings: Philippine DPWH flood-control contracts (`2018` to `2025`)

**Bottom line:** Across **9,855 validated DPWH flood-control contracts** worth **PHP 547.60 billion**, public spending grew sharply in `2023-2024` due to higher per-contract prices across both Solo and Joint Venture awards (not a shift toward Joint Ventures). While the national contractor market is competitive (`HHI = 28.99`), four local markets cross the high-concentration threshold (`HHI >= 2,500`), `55.66%` of contracts finished behind schedule, and `64.45%` carry one vague work-type label that obscures what physical infrastructure was built.

All numbers below come directly from governed `dbt-duckdb` Gold marts (`obt_flood_control_serving`), `eda.json`, `stats.json`, and `ml_risk.json`. Explore them in the [interactive Marimo notebook](https://jpsam07.github.io/infrapulse-ph/notebook/). Every anomaly is an objective data-quality or statistical audit signal, not a legal finding.

## 1. What: Scale, coverage bias, and data integrity

- **Portfolio scale:** `9,855` contracts across `2,409` unique contractors totaling `PHP 547.60B` (`0.00 PHP` centavo reconciliation drift across Bronze, Silver, and `dbt` Gold).
- **Reporting concentration:** `92.9%` (`9,154` contracts) occur in `2022` to `2024`. Years `2018-2020` and `2025` have partial public reporting (`< 1%` each) and should not be read as full-year spending totals.
- **Recurring raw data defects:** `666` contracts omit municipality, `60` fail PSA PSGC province-to-region validation (such as `24EE0036`, tagging a Roxas, Palawan river project under Isabela), and raw date fields mix Unix milliseconds, `MM/DD/YYYY`, and `YYYY-MM-DD` within the same row.

## 2. What: Contract sizing, ABC ceiling overages, and mix-rate decomposition

- **Bimodal contract sizing:** Median contract cost is `PHP 48.99M` (`IQR = PHP 60.80M`, `MAD = PHP 28.21M`), clustering in two distinct bands: `PHP 25M-50M` (`3,365` contracts) and `PHP 75M-100M` (`2,295` contracts worth `PHP 211.11B`).
- **Why average costs rose (`+PHP 10.53M`):** Mean contract cost increased from `PHP 49.24M` in `2021-2022` to `PHP 59.77M` in `2023-2024`. Mix-rate decomposition (`identity residual = 5.33e-15`) proves **`+PHP 10.60M`** came from within-group price increases (Solo `PHP 45.70M -> PHP 56.17M`; Joint Venture `PHP 71.46M -> PHP 82.86M`) while JV share barely moved (`13.76% -> 13.51%`, `-PHP 0.07M` mix effect). No Simpson's paradox reversal occurred.
- **Approved Budget for the Contract (`ABC`) ceiling:** Of `770` contracts reporting `ContractCost > ABC`, `509` are rounding-only (`0.00%` rounded), `145` sit within `+1%`, and **`116` exceed `ABC` by more than `+1%`** (`PHP 6.07B`, led by `22JA0038` at `+7.72%` and `23I00087` at `+3.26%`). Separately, `109` multi-component ContractIDs (like `23FA0034`) repeat one parent `ABC` across sub-rows.

## 3. So what: Schedule delays, local concentration, and rainfall alignment

- **Schedule delays:** `911` contracts (`9.25%`) finished more than `30` days after their original completion date, and `291` more than `180` days after it (up to `+1,628` days on `18EB0118`). Counting anything `2` or more days past target gives `1,214` (`12.32%`). Another `4,269` contracts are dated exactly one day after target and count as on time ([ADR-0016](adr/0016-one-day-schedule-tolerance.md)).
- **National competition vs local concentration:** Nationally, contractor share is dispersed (`HHI = 28.99`; top firm holds `1.51%`, top 5 hold `6.34%`). Zooming into provinces and cities with `>= 20` projects reveals **4 highly concentrated local markets (`HHI >= 2,500`)**: `MUNTINLUPA CITY` (`3,055.6`), `APAYAO` (`2,834.0`), `IFUGAO` (`2,570.1`), and `LAS PIÑAS CITY` (`2,530.8`). Joint Ventures win `60%` larger median contracts (`PHP 77.16M` vs `PHP 48.25M`).
- **Rainfall vs regional spending (observational):** Across `2021-2024`, **Region III** led total spending (`PHP 97.30B`, `2,282 mm/year` average rainfall) across wide alluvial floodplains, whereas **Region XI** recorded the highest rainfall (`3,666 mm/year`) with `PHP 20.53B` spent. Rainfall alone does not dictate budget allocation because river-basin topography, population exposure, and asset density act as unmeasured confounders.
- **Label opacity:** `6,352` contracts (`64.45%`) share the catch-all label `Construction of Flood Mitigation Structure`. Full-ledger triage routes `6,265` (`63.57%`) to human review instead of guessing on vague titles.

## 4. Now what: Actionable audit and engineering recommendations

1. **Use the delay model to order reviews, not to replace them:** At the threshold chosen on 2023 data, it flags `640` of the 2024 contracts (`27.20%`) and catches `76.3%` of severe delays (95% interval `65.4%` to `87.3%`). Only about 1 flag in 14 is a severe delay. It ranks better than region and work-type averages (PR-AUC `0.2083` (95% interval `0.1304` to `0.3158`) vs `0.0907`), but the test year has only `59` severe delays. See [METHODOLOGY.md](METHODOLOGY.md) for limits.
2. **Focus fiscal variance reviews on the `116` material over-ABC contracts (`> +1%`):** Filtering out the `509` centavo-rounding rows concentrates reviewer hours on the `PHP 6.07B` subset where reported cost materially exceeds the RA 9184/12009 ceiling.
3. **Require physical structure codes and PSGC validation at tender publication:** Enforcing structured work-type codes (revetment, floodwall, pumping station, slope protection, dredging, dike) and PSA PSGC province-to-region lookup at data entry would eliminate `60` geographic errors and `64.45%` label opacity at the source.
4. **Close the human-review loop:** As reviewers resolve escalated items in `human_review_queue`, run `infrapulse sync-feedback` to write verified labels back into `gold_verified_work_type_overrides` and `eval/feedback_labels.jsonl`, improving Tier 1 Supervised NLP coverage over time.
