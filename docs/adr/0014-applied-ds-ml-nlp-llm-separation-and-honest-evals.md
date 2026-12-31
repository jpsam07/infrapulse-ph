# 0014: Separate heuristics, classical tabular ML, supervised NLP, and LLM escalation with honest evals

> [ADR-0015](0015-point-in-time-evaluation-and-bm25-default.md) replaces the evaluation split, threshold selection, and search default described here.

In earlier milestones ([ADR-0003](0003-six-class-flood-taxonomy-and-hitl-escalation.md) and [ADR-0011](0011-sqlalchemy-postgres-pgvector-oltp-and-hybrid-search.md)), the default work-type classifier in `src/infrapulse/triage.py` used 30 hand-coded regex rules with fixed confidence arithmetic, `src/infrapulse/features.py` wrote Delta-pinned Parquet snapshots consumed by zero models, `src/infrapulse/search.py` evaluated retrieval over a 150-row subset instead of the full 9,855-contract corpus, and `src/infrapulse/eda.py` omitted formal inferential statistics. Calling regex rules an AI classifier or scoring retrieval on a tiny subset obscures real model quality and blurs engineering boundaries.

We will enforce a strict separation across four analytical and modeling layers, all tested deterministically offline in Tier 1:

1. **Inferential statistics (`src/infrapulse/stats.py`):** Compute exact **Mix-rate decomposition** to guard against **Simpson's paradox**, deterministic **Bootstrap confidence interval** estimates on medians and ratios, nonparametric **Permutation test** comparisons with **Benjamini-Hochberg FDR (False Discovery Rate)** control, and explicit observational-vs-causal confounder caveats.
2. **Classical tabular ML (`src/infrapulse/ml_risk.py`):** Consume Delta-pinned feature snapshots from `src/infrapulse/features.py` to predict Severe Schedule Delay Risk (`> 90 days late`) strictly from at-award features (enforced by an automated **Temporal leakage** test rejecting post-award columns). Train and evaluate on a chronological out-of-time split (`infra_year <= 2023` train to `2024` test), benchmarked against a region/work-type heuristic baseline using **PR-AUC (Precision-Recall Area Under the Curve)**, ROC-AUC, Brier score, ECE, subgroup slice checks, a **Cost-matrix threshold** (`tau*`), per-contract **SHAP (SHapley Additive exPlanations)** or exact tree attributions, MLflow logging, and **Drift monitoring (PSI and KS)**.
3. **Honest 3-tier work-type classification (`src/infrapulse/triage.py` and `src/infrapulse/eval.py`):** Label existing regex rules explicitly as Tier 0 (`heuristic_rules`), add Tier 1 (`supervised_nlp_ml`) using offline `scikit-learn` TF-IDF word and character n-grams with calibrated logistic regression evaluated on a strict held-out stratified split, and scope Tier 2 (`llm_adapter`) to ambiguous or escalated contracts with prompt-injection guards.
4. **Full-corpus Hybrid Search (`src/infrapulse/search.py`) and honest geospatial serving:** Benchmark BM25-only, Dense-only, and Hybrid RRF (`k = 60`) over all 9,855 contracts, and render normalized Philippine regional rates in `Leaflet` (`BSD-2-Clause`) paired with a sorted horizontal bar chart to control **Map area bias**.

## Considered options

- **Keep regex rules as the primary classifier and add an optional LLM only:** Leaves no trained classical ML or supervised NLP model in the default offline path and leaves `features.py` snapshots unused.
- **Evaluate tabular ML with a random train/test split:** Inflates apparent accuracy by leaking future contractor and regional trends into the training set; a chronological `<= 2023 -> 2024` split mirrors real at-award deployment.
- **Ship heavy deep-learning checkpoints or require paid LLM APIs in CI:** Breaks the `$0`, zero-GPU, offline `< 20s` Tier 1 execution contract.

## Consequences

- Every modeling technique is named accurately in code, APIs, UI panels, and documentation, with an explicit heuristic baseline beside every learned model.
- Adding `scipy`, `statsmodels`, and `scikit-learn` keeps Tier 1 lightweight and deterministic while replacing placeholder metrics with real out-of-time and out-of-sample evaluation receipts.
- `eval/ml_baseline.json`, `eval/baseline.json`, and `eval/search_baseline.json` act as offline regression gates across tabular ML, 3-tier NLP classification, and full-corpus retrieval.
