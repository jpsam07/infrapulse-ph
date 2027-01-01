# applied-ds-ml-nlp-llm-lifecycle Specification

## Purpose
Deliver rigorous, code-executed inferential statistics, a leakage-free Classical Tabular ML risk model consuming Delta-pinned feature snapshots, an honest 3-tier work-type classification ladder separating rule heuristics from offline supervised NLP and optional LLM escalation, and full-corpus 9,855-contract Hybrid Search evaluation.

## Requirements

### Requirement: Deterministic inferential statistics and Simpson's paradox guard
The system SHALL implement `src/infrapulse/stats.py` computing mix-rate decomposition (`delta_y = delta_y_rate + delta_y_mix + interaction`), deterministic bootstrap 95% confidence intervals on medians and ratios, nonparametric permutation tests with Benjamini-Hochberg false discovery rate (FDR) adjustment across regional comparisons, and explicit observational-vs-causal confounder framing exported to static Gold `stats.json`.

#### Scenario: Mix-rate decomposition satisfies exact accounting identity
- **WHEN** `src/infrapulse/stats.py` decomposes year-over-year or group-level cost and delay shifts on real public DPWH rows
- **THEN** `rate_effect + mix_effect + interaction_effect` equals the observed aggregate change within floating-point tolerance (`1e-9`), bootstrap CIs are reproducible under a fixed seed, and permutation p-values include Benjamini-Hochberg adjusted q-values

### Requirement: Leakage-free Classical Tabular ML delay-risk model
The system SHALL implement `src/infrapulse/ml_risk.py` consuming Delta-pinned feature snapshots from `src/infrapulse/features.py` to predict Severe Schedule Delay Risk (`> 90 days late`) using strictly at-award features on a chronological split (fit `infra_year <= 2022`, choose `tau*` on 2023, refit `<= 2023`, test once on 2024). Training labels and contractor history SHALL use only outcomes settled at that point in time.

#### Scenario: Automated leakage guard rejects post-award features
- **WHEN** post-award columns such as `completion_date_actual` or `schedule_variance_days` are supplied to the tabular ML feature builder
- **THEN** the feature pipeline raises a deterministic leakage validation error before training begins

### Requirement: Delay-risk model evaluation receipts
The system SHALL benchmark the delay-risk model against a naive region/work-type heuristic baseline with PR-AUC, ROC-AUC, Brier score, ECE, subgroup slice metrics (Region, JV vs Solo, Cost Tier), economic cost-matrix threshold `tau*`, bootstrap confidence intervals, per-contract additive drivers, MLflow logging, and PSI/KS drift checks.

#### Scenario: Out-of-time Classical ML model beats heuristic baseline and logs drift
- **WHEN** `infrapulse eval-ml --check-baseline eval/ml_baseline.json` executes offline against real DPWH contract fixtures
- **THEN** the chronological out-of-time model outperforms the heuristic baseline on PR-AUC, emits calibrated probabilities, subgroup slice receipts, cost-matrix `tau*`, per-contract feature attributions, PSI/KS drift metrics, and an offline MLflow JSONL receipt

### Requirement: Honest 3-tier work-type classification ladder
The system SHALL refactor `src/infrapulse/triage.py` and `src/infrapulse/eval.py` into three explicitly separated tiers: Tier 0 `heuristic_rules` (non-ML regex baseline), Tier 1 `supervised_nlp_ml` (offline `scikit-learn` TF-IDF word + char n-grams + Calibrated Logistic Regression evaluated on a strict held-out stratified split with zero train-test leakage), and Tier 2 `llm_adapter` (optional pluggable LLM adapter scoped to ambiguous or escalated contracts with prompt-injection tests).

#### Scenario: Tier 1 Supervised NLP evaluates strictly out-of-sample with zero overlap
- **WHEN** `infrapulse eval --check-baseline eval/baseline.json` runs offline
- **THEN** evaluation receipts report separate metrics for Tier 0 (`heuristic_rules`) and Tier 1 (`supervised_nlp_ml`), verify disjoint train and test `ContractID` sets, and enforce committed Macro F1 regression gates, and mark the labels as rule-derived rather than human-verified

#### Scenario: Tier 2 LLM adapter rejects prompt-injection payloads safely
- **WHEN** a project description contains adversarial prompt-injection text targeting the Tier 2 LLM parser
- **THEN** strict schema validation and taxonomy whitelisting prevent invalid class output and route malformed or low-confidence results to `human_review_queue`

### Requirement: Full-corpus Hybrid Semantic Search evaluation
The system SHALL upgrade `src/infrapulse/search.py` and `eval/search_queries.jsonl` to evaluate BM25-only vs Dense-only vs Hybrid RRF (`k = 60`) over the full 9,855-contract corpus (not a 150-row subset) across realistic exact, paraphrased, geographic, and multi-scope queries.

#### Scenario: Full-corpus IR benchmark reports honest BM25, Dense, and RRF comparison
- **WHEN** `infrapulse eval-search --check-baseline eval/search_baseline.json` executes offline over the full corpus
- **THEN** it reports separate `Recall@5`, `MRR`, and `NDCG@5` scores for BM25-only, Dense-only, and Hybrid RRF, uses BM25 as the default mode, and fails if BM25 `Recall@5` or Hybrid RRF regresses below `eval/search_baseline.json`
