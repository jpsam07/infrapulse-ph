# Production ML, inferential statistics, 3-tier NLP, and full-corpus search

> Sources: InfraPulse PH Phase C verification receipts (`stats.json`, `ml_risk.json`, `search_eval.json`, `eval.json`), 2026-12-31
> Raw: [Production lifecycle overhaul verification receipt](../../raw/product/2026-12-31-production-lifecycle-overhaul-verification.md)
> Updated: 2026-12-31

## Overview

`ADR-0014` enforces a strict boundary between deterministic heuristics, inferential statistics, Classical Tabular ML, Supervised Offline NLP, Generative AI escalation, and full-corpus Information Retrieval so every claim carries an honest, out-of-sample evaluation receipt.

## Inferential statistics (`src/infrapulse/stats.py`)

- **Mix-rate decomposition (`2021-2022` vs `2023-2024` mean contract cost by JV vs Solo):** Total shift `+PHP 10.53M` (`PHP 49.24M -> PHP 59.77M`) decomposes into `+PHP 10.60M` within-group rate effect, `-PHP 0.07M` mix effect, and `-PHP 0.002M` interaction (`identity residual = 5.33e-15`, zero Simpson's reversal).
- **Uncertainty and multiple testing:** Seeded (`seed = 42`) `scipy.stats.bootstrap` 95% CIs on medians/ratios and `scipy.stats.permutation_test` with Benjamini-Hochberg FDR correction (`statsmodels`). All associations carry explicit `observational_descriptive` causal boundaries.

## Classical Tabular ML (`src/infrapulse/ml_risk.py`)

- **Task and split:** Predicts severe schedule delay (`schedule_variance_days > 90`) from strictly at-award features in `obt_flood_control_serving` (`<= 2023` train `7,463` rows -> `2024` held-out test `2,353` rows). Automated unit tests reject post-award leakage columns.
- **Metrics:** Calibrated `HistGradientBoostingClassifier` reaches `0.2429` PR-AUC vs `0.0721` region/work-type heuristic (`+0.1708` lift), `0.8564` ROC-AUC, `0.0225` Brier, and `0.0305` ECE.
- **Decision policy, explainability, and drift:** Economic cost-matrix threshold `tau* = 0.11` flags `238` contracts (`10.11%`) at `67.8%` recall (`PHP 9.30M` expected net audit value). Surfacing additive per-contract drivers, subgroup slices, PSI/KS drift checks, and `MLflow` logs completes the MLOps loop.

## 3-tier work-type classification and full-corpus search

- **Classification ladder (`150` real contracts):** Tier 0 Heuristic Rules (`0.9802` macro F1, `0.1364` ECE, non-ML baseline), Tier 1 Offline Supervised NLP (`scikit-learn` TF-IDF + Calibrated Logistic Regression: `0.8825` 5-fold OOF / `0.8706` 70/30 holdout, zero overlap), and Tier 2 Pluggable LLM Adapter (`Ollama` / Gemini / Anthropic) scoped strictly to escalated rows with prompt-injection sanitization. Resolved reviews sync back via `infrapulse sync-feedback` to `gold_verified_work_type_overrides`.
- **Full-corpus Hybrid Search (`9,698` contracts):** Evaluated across all unique contracts in `infrapulse.duckdb` comparing BM25 (`Recall@5 = 1.00`, `MRR = 0.8444`, `NDCG@5 = 0.8788`), Dense SVD-64 (`Recall@5 = 0.3333`), and Hybrid RRF `k = 60` (`Recall@5 = 0.7667`, `MRR = 0.6340`, `NDCG@5 = 0.6550`).

## See also

- [Accepted architecture decisions and layers](../architecture/accepted-decisions-and-layers.md)
- [Civic-ledger web application](../product/civic-ledger-web-app.md)
