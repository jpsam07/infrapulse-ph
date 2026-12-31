# Audit corrections receipt for ADR-0015 (2026-12-31)

Source commands, run on the full local warehouse (`data/warehouse/infrapulse.duckdb`) with scikit-learn 1.9.1:

- `uv run infrapulse eval-ml --write-baseline eval/ml_baseline.json`
- `uv run infrapulse eval --write-baseline eval/baseline.json`
- `uv run infrapulse eval-search --db-path data/warehouse/infrapulse.duckdb --provider tfidf_svd --write-baseline eval/search_baseline.json`

| Measure | Before | After |
|---|---|---|
| Delay PR-AUC | 0.2429 | 0.2083 (95% interval 0.1304 to 0.3158) |
| Baseline PR-AUC | 0.0721 | 0.0907 (0.0596 to 0.1400) |
| Threshold and source | 0.11, chosen on 2024 test rows | 0.04, chosen on 2023 rows |
| Flagged in 2024 | 238 (10.11%) | 640 (27.20%) |
| Recall | 0.6780 | 0.7627 (0.6538 to 0.8730) |
| Precision | not reported | 0.0703 (0.0505 to 0.0909) |
| Assumed net value | PHP 9.30M | PHP 3.00M; -5.18M at half benefit; -6.60M at double review cost |

Test year: 2,353 rows, 59 severe delays. Training: 6,430 rows with settled labels.

Classifier: 147 of 150 stored labels match the Tier 0 rules. Label notes read as rule output, so the score is agreement, not accuracy.

Search on 9,698 contracts and 15 queries, Recall@5: BM25 1.0000, hybrid 0.7667, dense 0.3333.

## Blind sample and consistency pass

ADR-0015 is the fifteenth accepted decision in the ADR register (0001 to 0015): point-in-time evaluation, rule-agreement wording, and BM25 as the default search.

`uv run infrapulse score-blind --write-baseline` on 150 contracts outside the 150-row evaluation set, labeled by `ai:claude-opus-5-6` from contract text before scoring. No person has checked the labels, and the model had seen the rule code earlier.

| Tier | Accuracy (95% Wilson interval) | Macro F1 |
|---|---|---|
| Tier 0 rules | 0.8933 (0.8338 to 0.9333) | 0.8387 |
| Tier 1 supervised NLP | 0.8733 (0.8106 to 0.9174) | 0.7775 |

- The Data Quality rule counts summed two stored batches (1,540 / 1,332 / 120). The latest batch gives 770 / 666 / 60.
- The data-quality gate runs 7 rules: 4 blocking and 3 flags. Docs had said 6.
- dbt builds 11 models. The package, API, and web app all report version 2.0.0. The web app and notebook use Apache ECharts 6.1.0.
- Every notebook link in the web app uses the label "Open interactive Marimo notebook" and opens `./notebook/`.
