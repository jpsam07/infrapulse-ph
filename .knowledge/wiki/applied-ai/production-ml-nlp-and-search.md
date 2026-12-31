# Production ML, inferential statistics, 3-tier NLP, and full-corpus search

> Sources: InfraPulse PH Phase C verification receipts (`stats.json`, `ml_risk.json`, `search_eval.json`, `eval.json`), 2026-12-31
> Raw: [Audit corrections receipt](../../raw/applied-ai/2026-12-31-audit-corrections.md), [Production lifecycle overhaul verification receipt](../../raw/product/2026-12-31-production-lifecycle-overhaul-verification.md)
> Updated: 2026-12-31

## Overview

`ADR-0014` enforces a strict boundary between deterministic heuristics, inferential statistics, Classical Tabular ML, Supervised Offline NLP, Generative AI escalation, and full-corpus Information Retrieval so every claim carries an honest, out-of-sample evaluation receipt.

## Inferential statistics (`src/infrapulse/stats.py`)

- **Mix-rate decomposition (`2021-2022` vs `2023-2024` mean contract cost by JV vs Solo):** Total shift `+PHP 10.53M` (`PHP 49.24M -> PHP 59.77M`) decomposes into `+PHP 10.60M` within-group rate effect, `-PHP 0.07M` mix effect, and `-PHP 0.002M` interaction (`identity residual = 5.33e-15`, zero Simpson's reversal).
- **Uncertainty and multiple testing:** Seeded (`seed = 42`) `scipy.stats.bootstrap` 95% CIs on medians/ratios and `scipy.stats.permutation_test` with Benjamini-Hochberg FDR correction (`statsmodels`). All associations carry explicit `observational_descriptive` causal boundaries.

## Classical Tabular ML (`src/infrapulse/ml_risk.py`)

- **Task and split:** Predicts severe delay (`schedule_variance_days > 90`) from facts known at contract start. Fits on `<= 2022`, chooses the threshold on 2023, refits on `<= 2023` (`6,430` settled rows), and tests once on 2024 (`2,353` rows, `59` severe delays). Contractor history counts only outcomes settled before each start date.
- **Metrics:** PR-AUC `0.2083` (95% interval `0.1304` to `0.3158`) vs `0.0907` baseline. ROC-AUC `0.8299`, Brier `0.0222`, ECE `0.0176`.
- **Decision policy:** `tau* = 0.04` flags `640` contracts (`27.20%`) at `76.3%` recall and `7.0%` precision. The peso value (`PHP 3.00M`) rests on assumed costs and turns negative when the benefit is halved, so it is not a saving claim.

## 3-tier work-type classification and full-corpus search

- **Classification ladder:** Tier 0 rules (`0.9802`) and Tier 1 supervised NLP (`0.8825` 5-fold, `0.8706` holdout) are scored for agreement with 150 rule-derived labels. On 150 other contracts labeled blind by an AI model, Tier 0 scores `0.8933` accuracy (`0.8338` to `0.9333`) and Tier 1 scores `0.8733`. No person has checked those labels. Tier 2 is an optional LLM adapter for escalated rows.
- **Search (`9,698` contracts, 15 queries):** BM25 is the default (`Recall@5 = 1.00`, `MRR = 0.8444`). Hybrid RRF (`0.7667`) and dense SVD-64 (`0.3333`) stay experimental because dense vectors blur rare place names.

## See also

- [Accepted architecture decisions and layers](../architecture/accepted-decisions-and-layers.md)
- [Civic-ledger web application](../product/civic-ledger-web-app.md)
