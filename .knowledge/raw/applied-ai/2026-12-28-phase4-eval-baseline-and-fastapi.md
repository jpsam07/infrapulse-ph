# Phase 4 applied-AI evaluation baseline and FastAPI v1 surface

> Source: Local repository eval/baseline.json (evaluated 2026-12-28T08:49:29Z) and src/infrapulse/api.py
> Collected: 2026-12-28
> Published: 2026-12-28

## Offline deterministic evaluation baseline (eval/labeled_projects.jsonl)

- Provider: offline_deterministic
- Total samples: 150 stratified real DPWH projects (25 per class across 6 structural classes)
- Accuracy: 0.98 (98.0%)
- Macro F1: 0.9802 (weighted F1: 0.9802)
- Expected Calibration Error (ECE): 0.1364 across 4 populated confidence bins (0.6-0.7: 25 rows, 0.88 accuracy; 0.7-0.8: 3 rows, 1.0 accuracy; 0.8-0.9: 111 rows, 1.0 accuracy; 0.9-1.0: 11 rows, 1.0 accuracy)
- Regression gate: infrapulse eval --check-baseline eval/baseline.json fails CI if macro F1 or weighted F1 drops by more than 0.01.

## Per-class metrics (support = 25 each)

- floodwall_revetment: precision 1.0, recall 0.92, F1 0.9583
- drainage_pumping: precision 1.0, recall 1.0, F1 1.0
- slope_protection: precision 1.0, recall 1.0, F1 1.0
- dredging_desilting: precision 1.0, recall 0.96, F1 0.9796
- dike_levee: precision 1.0, recall 1.0, F1 1.0
- multi_scope_unclear: precision 0.8929, recall 1.0, F1 0.9434

## Human-in-the-loop (HITL) escalation results

- Total escalated: 43 of 150 projects (28.67%)
- Trigger counts (a single project may hit multiple triggers): low_confidence 28, cost_exceeds_abc 9, high_value_contract (>= PHP 100M) 7, psgc_region_mismatch 1.
- Misclassified rows (3 total, all safely fell back to multi_scope_unclear at 0.68 confidence so all 3 escalated to human review):
  1. 23DB0016 (gold floodwall_revetment): "Construction of Riverbank Protection along Binambang River, Sta. 0 + 000 - Sta. 0 + 536 (Upstream L/S) at Balayan, Batangas"
  2. 23DI0053 (gold floodwall_revetment): "Construction of Structure for Riverbank Protection along Sta. Rosa River, (near CALAX), Sta. Rosa City, Laguna"
  3. 22PA0187 (gold dredging_desilting): "Rechanneling of Baay River, Lagangilang Section, Lagangilang, Abra"

## FastAPI /api/v1 service

- Endpoints: GET /health, GET /ready, GET /api/v1/kpis/regional, GET /api/v1/kpis/contractors, GET /api/v1/kpis/rainfall-vs-spend, GET /api/v1/projects, GET /api/v1/dq/runs, GET /api/v1/dq/quarantine, POST /api/v1/triage, GET /api/v1/review-queue, PATCH /api/v1/review-queue/{review_id}.
- Error contract: RFC 7807 (application/problem+json) with OpenAPI 3.1 exported to docs/openapi.json.
