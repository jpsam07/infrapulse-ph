# Analytical, statistical, ML, and geospatial methodology

This document explains how InfraPulse PH computes exploratory statistics, inferential tests, tabular ML risk scores, work-type classifications, hybrid search benchmarks, and normalized geospatial maps without leaking future information or misstating correlation as causation.

## 1. Exploratory data analysis and hygiene boundaries (`src/infrapulse/eda.py`)

All EDA receipts (`web/public/data/eda.json`) are computed deterministically from the governed DuckDB/`dbt` Gold layer and shared across the React `Story` view and the [interactive Marimo notebook](https://jpsam07.github.io/infrapulse-ph/notebook/) (`notebooks/01_flood_control_story.py`), guaranteeing zero numeric drift.

- **Row meaning:** One row is one project. `9,855` projects sit under `9,698` ContractIDs, because `109` contracts cover several projects.
- **Completion window:** The source lists only projects completed from `2022-07-01` to `2025-05-30`, which `eda.py` computes from the data ([ADR-0017](adr/0017-completion-window-and-project-grain.md)). `92.9%` (`9,154`) therefore belong to `2022` to `2024`. The `eda.json` receipt also reports the late rate without the `135` projects due before the window opened (`8.07%` instead of `9.25%`). This removes the most direct bias, not all of it.
- **Robust location and spread:** Because contract costs are right-skewed and bimodal (`25M-50M` and `75M-100M` peaks), InfraPulse PH reports median (`PHP 48.99M`), interquartile range (`IQR = PHP 60.80M`), median absolute deviation (`MAD = PHP 28.21M`), and 5% trimmed mean alongside arithmetic mean.
- **Over-ABC stratification:** Raw `ContractCost > ABC` (`770` projects) is split into rounding-only (`509` rows at `0.00%` rounded), minor (`145` rows within `+1%`), and material (`116` rows exceeding `+1%`, `PHP 6.07B`). Multi-component contracts (`109` repeated ContractIDs like `23FA0034`) are flagged separately so repeated parent `ABC` figures are not misread as duplicate funding.

## 2. Statistical inference and observational boundaries (`src/infrapulse/stats.py`)

Every inferential statistic in `web/public/data/stats.json` is seeded (`seed = 42`) and unit-tested in `tests/test_stats_and_ml_risk.py`:

- **Mix-rate decomposition (Simpson's paradox guard):** Decomposes period-over-period shifts ($\Delta y = \Delta y^x + \Delta y^w + \Delta w \cdot \Delta x$) into within-group rate change, structural mix shift, and interaction with exact identity verification (`residual = 5.33e-15`). Comparing `2021-2022` (`PHP 49.24M`) to `2023-2024` (`PHP 59.77M`) by Joint Venture vs Solo status shows `+PHP 10.60M` rate effect and `-PHP 0.07M` mix effect (zero Simpson's reversal).
- **Bootstrap 95% confidence intervals:** Uses `scipy.stats.bootstrap` (percentile method) on skewed medians and JV-vs-Solo cost ratios rather than assuming Gaussian normality.
- **Nonparametric permutation tests with Benjamini-Hochberg FDR:** Regional difference tests use `scipy.stats.permutation_test` adjusted with `statsmodels.stats.multitest.multipletests(method="fdr_bh")` to control false discovery rate across multiple regions.
- **Observational vs causal boundary:** All rainfall-vs-spend, JV-vs-Solo, and regional delay associations are strictly **observational** (`problem_class: "observational_descriptive"`). Unmeasured confounders (river-basin topography, urban asset density, congressional district allocations, typhoon landfall timing) prevent causal attribution without a valid natural experiment or instrumental variable.

## 3. Classical Tabular ML: Severe Schedule Delay Risk (`src/infrapulse/ml_risk.py`)

- **Target definition:** Binary severe schedule delay (`schedule_variance_days > 90`) on contracts with recorded actual completion dates.
- **At-award features only:** The 14 features are listed in `AT_AWARD_NUMERIC_FEATURES` and `AT_AWARD_CATEGORICAL_FEATURES` in `src/infrapulse/ml_risk.py`. A test (`test_temporal_leakage_guard_rejects_post_award_columns`) rejects post-award columns such as `completion_date_actual` and `schedule_variance_days`.
- **Point-in-time contractor history:** An outcome counts as settled when the contract completes, or on day 91 past its due date. Each contract sees only outcomes settled before its own start date. The start date stands in for the award date, which the source does not publish.
- **Three-step chronological split:** Fit on `infra_year <= 2022`, choose the threshold on 2023 (`3,463` rows, `138` severe delays), refit on `infra_year <= 2023` (`6,430` rows with settled labels), then score 2024 once (`2,353` rows, only `59` severe delays).
- **Result:** The calibrated `HistGradientBoostingClassifier` reaches PR-AUC `0.2083` (95% interval `0.1304` to `0.3158`) against `0.0907` for a region and work-type rate baseline. The lift is `0.1176` (`0.0442` to `0.2160`). Intervals come from 1,000 bootstrap resamples of whole ContractIDs. ROC-AUC is `0.8299`, Brier `0.0222`, and ECE `0.0176`.
- **Decision threshold, slices, attributions, and drift:**
  - **Review threshold (`tau* = 0.04`, chosen on 2023):** Flags `640` of the 2024 projects (`27.20%`). It catches `76.3%` of severe delays (95% interval `65.4%` to `87.3%`) at `7.0%` precision, so about 1 flag in 14 is a severe delay.
  - **Peso value is illustrative:** With assumed values (`PHP 500k` per caught delay, `PHP 25k` per review, `PHP 250k` per missed delay) the 2024 net is `PHP 3.00M`. It falls to `-PHP 5.18M` if the benefit is halved and `-PHP 6.60M` if the review cost is doubled. Do not read it as a proven saving.
  - **Missing contracts:** The ledger lists completed contracts only. Contracts from 2024 that were still open at the snapshot are absent, so the 2024 delay rate is probably understated.
  - **Window sensitivity:** Older training projects are listed only if they finished after July 2022, which over-represents late ones. In a one-time check that removed every project due before the window, PR-AUC was `0.1806` (95% interval `0.1088` to `0.2976`) and the lift over the baseline was `0.0980` (`0.0358` to `0.2081`). The model still beats the baseline, by a smaller margin. The published model was not changed.
  - **Subgroup slices:** Reports PR-AUC, recall, and flag rate across Region, JV vs Solo, and Cost Tier.
  - **Per-contract explainability:** Computes additive feature attributions per scored contract so reviewers see top positive and negative risk drivers.
  - **Drift monitoring:** Computes Population Stability Index (`PSI`) and Kolmogorov-Smirnov (`KS`) tests between the `<= 2023` reference cohort and the `2024` scoring cohort, logging runs to `MLflow OSS`.

## 4. Work-type classification: agreement with rule-derived labels (`src/infrapulse/triage.py`, `eval.py`)

**These scores are not accuracy.** The 150 stored labels follow the same keyword logic as the Tier 0 rules, and 147 of 150 match. The scores show that the rules are stable and that Tier 1 can relearn them.

**Blind check:** `eval/blind_sample.csv` holds 150 other random contracts. An AI model (Claude) labeled them from the contract text alone, before any scoring. `infrapulse score-blind` gives these results (`eval/blind_baseline.json`, `ADR-0015`):

| Tier | Accuracy (95% interval) | Macro F1 |
|---|---|---|
| Tier 0 rules | `89.3%` (`83.4%` to `93.3%`) | `0.8387` |
| Tier 1 supervised NLP | `87.3%` (`81.1%` to `91.7%`) | `0.7775` |

- **Not human-verified:** The labeling model had seen the rule code earlier, so some shared bias is possible. A person should check the labels.
- **Macro F1 is unstable here:** Only one contract in the sample is dredging.
- **Main misses:** Titles that combine drainage with another structure, and bank protection worded in ways the rules do not cover. The rules were not changed after scoring.

| Tier | Method | Evaluation protocol | Verified receipt | Production role |
|---|---|---|---|---|
| **Tier 0** | `heuristic_rules` (keyword/regex patterns) | 150 real contracts with rule-derived labels | `0.9802` agreement F1, `0.1364` ECE, `28.67%` escalated | Fast, transparent zero-dependency baseline (explicitly non-ML) |
| **Tier 1** | `supervised_nlp_ml` (TF-IDF word+char n-grams + Logistic Regression) | Stratified 5-fold OOF and 70/30 holdout (zero overlap) | `0.8825` 5-fold OOF / `0.8706` 70/30 holdout agreement F1 | Learned offline classifier |
| **Tier 2** | `llm_adapter` (`Ollama` / Gemini / Anthropic) | Same `TriageInput -> TriageResult` contract + prompt-injection tests | Pluggable on escalated rows | Scoped strictly to ambiguous/escalated contracts (`confidence < 0.80` or `multi_scope_unclear`) |

Four hard safety triggers route contracts to `human_review_queue` regardless of tier: confidence `< 0.80`, `has_psgc_region_mismatch`, `cost_exceeds_abc`, or `contract_cost_php >= PHP 100M`. Resolved human reviews sync back to `dbt` Gold (`gold_verified_work_type_overrides`) and `eval/feedback_labels.jsonl`.

## 5. Search evaluation: BM25 is the default (`src/infrapulse/search.py`)

Fifteen queries (`eval/search_queries.jsonl`) run against all **`9,698`** contracts:

- **BM25-only (lexical):** `Recall@5 = 1.0000`, `MRR = 0.8444`, `NDCG@5 = 0.8788` (excels on exact ContractIDs, contractor names, and town names).
- **Dense-only (offline TF-IDF SVD-64):** `Recall@5 = 0.3333`, `MRR = 0.1933`, `NDCG@5 = 0.2270` (captures semantic overlap without exact token match, limited on opaque alphanumeric IDs).
- **Hybrid RRF (`k = 60`):** `Recall@5 = 0.7667`, `MRR = 0.6340`, `NDCG@5 = 0.6550`.

Hybrid loses because the queries name rivers, barangays, and structures that appear word for word in the contract text, which is what BM25 matches. The dense vectors blur those rare names together because most descriptions share the same boilerplate. Equal-weight fusion then lets weak dense ranks push correct BM25 hits down. Fifteen queries is a small set, so this supports BM25 as the default, not a general claim about hybrid search.

## 6. Geospatial normalization and map-area-bias control (`web/src/components/PhilippinesRegionalMap.tsx`)

- **Normalized rates only:** The `Leaflet` (`BSD-2-Clause`) regional choropleth (`web/public/geo/ph_regions.geojson`) plots normalized intensity metrics (spend per project, share of national spend, and PSGC mismatch rate) rather than raw project counts.
- **Official boundaries:** Shapes come from geoBoundaries PHL ADM1 (NAMRIA, PSA, and OCHA, 2020, CC BY 3.0 IGO), simplified by `tool/build_region_boundaries.py`. Islands under about 18 square kilometers are dropped. BARMM is gray because the source files its projects under Region IX or Region X.
- **Explicit interval disclosure:** Users can toggle classification breaks (`Quantile` vs `Equal Interval`) with explicit legend bin boundaries.
- **Paired sorted bar chart:** Because large landmass regions (such as Region II or CAR) visually dominate small high-density regions (such as NCR), the map is permanently paired with a sorted horizontal bar chart sharing the exact same metric and selection state.
