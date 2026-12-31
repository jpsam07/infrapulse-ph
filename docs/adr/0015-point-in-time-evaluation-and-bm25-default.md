# 0015: Evaluate with point-in-time data, name rule agreement plainly, and default to BM25

An audit of the [ADR-0014](0014-applied-ds-ml-nlp-llm-separation-and-honest-evals.md) evaluations found four results that looked stronger than the evidence allowed. The delay model chose its review threshold on the 2024 test year. Its contractor history and training labels included outcomes that were not settled yet at the time of scoring. The 150 classifier labels follow the same keyword logic as the classifier. Hybrid search was presented as the main search method although plain BM25 scored higher.

We will apply four rules:

1. **Threshold:** Fit on contracts up to 2022, choose `tau*` on 2023, refit on contracts up to 2023, and score 2024 once.
2. **Point-in-time data:** A contract's outcome is settled when it completes, or on day 91 past its due date. Training uses only labels settled before the training date. Contractor history counts only contracts settled before the scored contract starts.
3. **Classifier claims:** Report the 150-row score as agreement with rule-derived labels. Estimate accuracy only from labels assigned without seeing classifier output, and always say who assigned them (`infrapulse blind-sample`, then `infrapulse score-blind`).
4. **Search default:** Use BM25 in the CLI, `/api/v1/search`, and the web app. Keep hybrid search as an experiment at `/api/v1/search/hybrid`.

## Considered options

- **Keep the old numbers with a caveat:** Rejected because the threshold and history problems change the numbers, not only their interpretation.
- **Ask a language model to relabel the 150 rows:** Rejected as a replacement for human verification. An AI model did label the separate blind sample, and every report of that score says so.
- **Tune the hybrid weights until they beat BM25:** Rejected because 15 queries are too few to tune on and still trust the result.

## Consequences

- PR-AUC falls from `0.2429` to `0.2083` (95% interval `0.1304` to `0.3158`, 59 positive test cases). It still beats the region and work-type baseline (`0.0907`).
- The peso value is an illustration. It changes sign when the assumed benefit is halved or the review cost is doubled, so it is not presented as a saving.
- On 150 blind contracts labeled by an AI model, the rules score `89.3%` accuracy (95% interval `83.4%` to `93.3%`). The labeling model had seen the rules, so a person still needs to check the labels.
