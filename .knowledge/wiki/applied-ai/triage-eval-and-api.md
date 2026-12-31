# AI triage evaluation and FastAPI

> Sources: InfraPulse PH Phase 4 evaluation baseline (`eval/baseline.json`) and FastAPI spec, 2026-12-28
> Raw: [Phase 4 applied-AI evaluation baseline and FastAPI v1 surface](../../raw/applied-ai/2026-12-28-phase4-eval-baseline-and-fastapi.md)
> Updated: 2026-12-28

## Overview

The offline deterministic classifier resolves generic DPWH work-type descriptions into six structural categories with 0.9802 macro F1 agreement against 150 rule-derived labels (not measured accuracy, see `ADR-0015`), while escalating 43 of 150 records (28.67%) to human review. The FastAPI `/api/v1` service exposes the same warehouse KPIs, triage endpoint, and review queue with RFC 7807 error contracts.

## Evaluation performance and calibration

Evaluated on `eval/labeled_projects.jsonl` (25 balanced real contracts per class):

- **Macro F1 and weighted F1:** 0.9802 (CI regression gate fails if either drops by more than 0.01 against `eval/baseline.json`).
- **Per-class F1:** `drainage_pumping` (1.0), `slope_protection` (1.0), `dike_levee` (1.0), `dredging_desilting` (0.9796), `floodwall_revetment` (0.9583), and `multi_scope_unclear` (0.9434).
- **Expected Calibration Error (ECE):** 0.1364 across four populated confidence bins (`0.6-0.7`: 25 rows at 0.88 accuracy; `0.7-0.8`: 3 rows at 1.0 accuracy; `0.8-0.9`: 111 rows at 1.0 accuracy; `0.9-1.0`: 11 rows at 1.0 accuracy). The model is under-confident rather than over-confident, which biases edge cases safely toward human review.

## Human-review escalations and error analysis

Across the 150-project evaluation set, 43 projects (28.67%) routed to human review across overlapping triggers: `low_confidence` (28), `cost_exceeds_abc` (9), `high_value_contract` >= PHP 100M (7), and `psgc_region_mismatch` (1).

All 3 misclassified rows (`23DB0016` and `23DI0053` describing riverbank protection, and `22PA0187` describing river rechanneling) fell back conservatively to `multi_scope_unclear` at 0.68 confidence, so all 3 automatically entered human review instead of silently auto-approving wrong labels.

## FastAPI `/api/v1` surface

The typed backend serves health checks (`/health`, `/ready`), regional/contractor/rainfall KPIs (`/api/v1/kpis/*`), filtered project queries (`/api/v1/projects`), DQ run and quarantine inspection (`/api/v1/dq/*`), live triage (`POST /api/v1/triage`), and review-queue resolution (`GET /api/v1/review-queue`, `PATCH /api/v1/review-queue/{review_id}`), returning RFC 7807 (`application/problem+json`) errors documented in `docs/openapi.json`.

## See also

- [Accepted architecture decisions and layers](../architecture/accepted-decisions-and-layers.md)
- [Civic-ledger web application](../product/civic-ledger-web-app.md)
