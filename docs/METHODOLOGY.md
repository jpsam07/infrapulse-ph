# Analytical, statistical, ML, and geospatial methodology

This document explains how InfraPulse PH computes exploratory statistics, inferential tests, tabular ML risk scores, work-type classifications, hybrid search benchmarks, and normalized geospatial maps without leaking future information or misstating correlation as causation.

## 1. Exploratory data analysis and hygiene boundaries (`src/infrapulse/eda.py`)

All EDA receipts (`web/public/data/eda.json`) are computed deterministically from the governed DuckDB/`dbt` Gold layer and shared across the React `Story` view and the Marimo WASM notebook (`notebooks/01_flood_control_story.py`), guaranteeing zero numeric drift.

- **Coverage bias check:** `92.9%` (`9,154` of `9,855` contracts) fall in `2022` to `2024`. Years `2018` to `2020` and `2025` contain partial public reporting (`< 1%` each) and are flagged explicitly before any trend comparison.
- **Robust location and spread:** Because contract costs are right-skewed and bimodal (`25M-50M` and `75M-100M` peaks), InfraPulse PH reports median (`PHP 48.99M`), interquartile range (`IQR = PHP 60.80M`), median absolute deviation (`MAD = PHP 28.21M`), and 5% trimmed mean alongside arithmetic mean.
- **Over-ABC stratification:** Raw `ContractCost > ABC` (`770` contracts) is split into rounding-only (`509` rows at `0.00%` rounded), minor (`145` rows within `+1%`), and material (`116` rows exceeding `+1%`, `PHP 6.07B`). Multi-component contracts (`109` repeated ContractIDs like `23FA0034`) are flagged separately so repeated parent `ABC` figures are not misread as duplicate funding.

## 2. Statistical inference and observational boundaries (`src/infrapulse/stats.py`)

Every inferential statistic in `web/public/data/stats.json` is seeded (`seed = 42`) and unit-tested in `tests/test_stats_and_ml_risk.py`:

- **Mix-rate decomposition (Simpson's paradox guard):** Decomposes period-over-period shifts ($\Delta y = \Delta y^x + \Delta y^w + \Delta w \cdot \Delta x$) into within-group rate change, structural mix shift, and interaction with exact identity verification (`residual = 5.33e-15`). Comparing `2021-2022` (`PHP 49.24M`) to `2023-2024` (`PHP 59.77M`) by Joint Venture vs Solo status shows `+PHP 10.60M` rate effect and `-PHP 0.07M` mix effect (zero Simpson's reversal).
- **Bootstrap 95% confidence intervals:** Uses `scipy.stats.bootstrap` (percentile method) on skewed medians and JV-vs-Solo cost ratios rather than assuming Gaussian normality.
- **Nonparametric permutation tests with Benjamini-Hochberg FDR:** Regional difference tests use `scipy.stats.permutation_test` adjusted with `statsmodels.stats.multitest.multipletests(method="fdr_bh")` to control false discovery rate across multiple regions.
- **Observational vs causal boundary:** All rainfall-vs-spend, JV-vs-Solo, and regional delay associations are strictly **observational** (`problem_class: "observational_descriptive"`). Unmeasured confounders (river-basin topography, urban asset density, congressional district allocations, typhoon landfall timing) prevent causal attribution without a valid natural experiment or instrumental variable.

## 3. Classical Tabular ML: Severe Schedule Delay Risk (`src/infrapulse/ml_risk.py`)

- **Target definition:** Binary severe schedule delay (`schedule_variance_days > 90`) on contracts with recorded actual completion dates.
- **Strict at-award feature contract:** Features are drawn strictly from `obt_flood_control_serving` at contract award time (`abc_php`, `contract_cost_php`, `budget_variance_pct`, `is_joint_venture`, `infra_year`, `region_key`, `work_type_reported`, `has_psgc_region_mismatch`, `has_missing_municipality`, plus prior-year regional rain and contractor history computed without future leakage). Automated tests (`test_leakage_guard_rejects_post_award_columns`) reject any post-award column (`completion_date_actual`, `schedule_variance_days`, `is_delayed`).
- **Chronological out-of-time split:** Train strictly on `infra_year <= 2023` (`7,463` rows, `6.23%` positive rate) and evaluate on held-out `2024` (`2,353` rows, `2.51%` positive rate). Random splits are forbidden because they leak macro-year shocks.
- **Benchmark ladder:** Compares a non-ML **Region + Work-Type Heuristic Baseline** (`PR-AUC = 0.0721`, `ROC-AUC = 0.7633`, `Brier = 0.0282`, `ECE = 0.0472`) against a calibrated `HistGradientBoostingClassifier` (`PR-AUC = 0.2429`, `+0.1708` lift, `ROC-AUC = 0.8564`, `Brier = 0.0225`, `ECE = 0.0305`).
- **Decision threshold, slices, attributions, and drift:**
  - **Economic cost-matrix threshold (`tau* = 0.11`):** Maximizes expected net audit value (`PHP 500k` benefit per caught severe delay, `PHP 25k` audit review cost, `PHP 250k` missed-delay penalty), flagging `238` contracts (`10.11%`) at `67.8%` recall (`PHP 9.30M` expected net value).
  - **Subgroup slices:** Reports PR-AUC, recall, and flag rate across Region, JV vs Solo, and Cost Tier.
  - **Per-contract explainability:** Computes additive feature attributions per scored contract so reviewers see top positive and negative risk drivers.
  - **Drift monitoring:** Computes Population Stability Index (`PSI`) and Kolmogorov-Smirnov (`KS`) tests between the `<= 2023` reference cohort and the `2024` scoring cohort, logging runs to `MLflow OSS`.

## 4. Honest 3-Tier Work-Type Classification Ladder (`src/infrapulse/triage.py`, `eval.py`)

To separate deterministic rules, classical supervised NLP, and generative AI honestly (`ADR-0014`):

| Tier | Method | Evaluation protocol | Verified receipt | Production role |
|---|---|---|---|---|
| **Tier 0** | `heuristic_rules` (keyword/regex patterns) | 150-row stratified real eval set | `0.9802` macro F1, `0.1364` ECE, `28.67%` escalated | Fast, transparent zero-dependency baseline (explicitly non-ML) |
| **Tier 1** | `supervised_nlp_ml` (TF-IDF word+char n-grams + Calibrated Logistic Regression) | Stratified 5-fold OOF and 70/30 holdout (zero overlap) | `0.8825` 5-fold OOF / `0.8706` 70/30 holdout macro F1 | Learned offline classifier generalizing beyond exact keywords |
| **Tier 2** | `llm_adapter` (`Ollama` / Gemini / Anthropic) | Same `TriageInput -> TriageResult` contract + prompt-injection tests | Pluggable on escalated rows | Scoped strictly to ambiguous/escalated contracts (`confidence < 0.80` or `multi_scope_unclear`) |

Four hard safety triggers route contracts to `human_review_queue` regardless of tier: confidence `< 0.80`, `has_psgc_region_mismatch`, `cost_exceeds_abc`, or `contract_cost_php >= PHP 100M`. Resolved human reviews sync back to `dbt` Gold (`gold_verified_work_type_overrides`) and `eval/feedback_labels.jsonl`.

## 5. Full-Corpus Hybrid Search Evaluation (`src/infrapulse/search.py`)

Hybrid search (`eval/search_queries.jsonl`) is benchmarked across the full **`9,698`-contract** DuckDB corpus (not a 150-row subset), comparing:

- **BM25-only (lexical):** `Recall@5 = 1.0000`, `MRR = 0.8444`, `NDCG@5 = 0.8788` (excels on exact ContractIDs, contractor names, and town names).
- **Dense-only (offline TF-IDF SVD-64):** `Recall@5 = 0.3333`, `MRR = 0.1933`, `NDCG@5 = 0.2270` (captures semantic overlap without exact token match, limited on opaque alphanumeric IDs).
- **Hybrid RRF (`k = 60`):** `Recall@5 = 0.7667`, `MRR = 0.6340`, `NDCG@5 = 0.6550`. Reporting all three side-by-side prevents hiding lexical dominance behind a single blended number.

## 6. Geospatial normalization and map-area-bias control (`web/src/components/PhilippinesRegionalMap.tsx`)

- **Normalized rates only:** The `Leaflet` (`BSD-2-Clause`) regional choropleth (`web/public/geo/ph_regions.geojson`) plots normalized intensity metrics (`spend per project`, `over-ABC rate %`, `severe delay rate %`) rather than raw unnormalized project counts.
- **Explicit interval disclosure:** Users can toggle classification breaks (`Quantile` vs `Equal Interval`) with explicit legend bin boundaries.
- **Paired sorted bar chart:** Because large landmass regions (such as Region II or CAR) visually dominate small high-density regions (such as NCR), the map is permanently paired with a sorted horizontal bar chart sharing the exact same metric and selection state.
