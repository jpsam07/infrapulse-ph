# Business and functional requirements (BRD/FRD): InfraPulse PH

This document translates product goals in [PRODUCT.md](../PRODUCT.md) and accepted decisions in [docs/adr/README.md](adr/README.md) into testable functional and non-functional requirements.

## Business requirements

| ID | Requirement | Success measure |
|---|---|---|
| `BR-01` | Provide verifiable, zero-cost analytics on Philippine public flood-control infrastructure | 100% free OSS stack (`DuckDB`, `dbt-duckdb`, `FastAPI`, `React`, `ECharts`, GitHub Pages) with zero paid keys |
| `BR-02` | Surface real-world public data defects without silently corrupting financial KPIs | Blocking defects isolate into `quarantine_projects`; hygiene anomalies (`770` cost-over-ABC, `666` missing municipality, `60` PSGC mismatches) remain auditable |
| `BR-03` | Resolve generic DPWH work-type skew (`64.45%` catch-all label) with evaluated AI triage | 6-class taxonomy with `>= 0.85` agreement F1 on `150` rule-derived labels (`0.9802` baseline); `89.3%` accuracy (95% interval `83.4%` to `93.3%`) on 150 blind AI-labeled contracts, human check pending |
| `BR-04` | Keep humans in the loop on uncertain or high-risk contracts | Automatic routing to `human_review_queue` on low confidence (`< 0.80`), PSGC mismatch, cost-over-ABC, or `>= PHP 100M` |

## Functional requirements

| ID | Capability | Acceptance criteria | Verification |
|---|---|---|---|
| `FR-01` | Live acquisition with provenance (`infrapulse fetch`) | Downloads BetterGov CSV, PSA PSGC JSON, and Open-Meteo daily rainfall; writes SHA-256 `manifest.json` validated by Pydantic v2 | `test_provenance_manifest_contract_validates_and_rejects_bad_hash` |
| `FR-02` | Schema drift & DQ gate (`infrapulse build`) | Fails before Bronze load on missing required columns (`SchemaDriftError`); isolates blocking defects; records `meta_pipeline_runs` and `meta_dq_runs`; enforces ADR-0002 SLA thresholds under `--enforce-sla` | `test_schema_drift_raises_before_bronze_load`, `test_dq_sla_gate_warn_and_fail_enforcement` |
| `FR-03` | Idempotent crash recovery | Re-running after a mid-pipeline crash produces zero duplicate `global_id` rows in Silver/Gold | `test_failure_and_idempotent_rerun_produces_zero_duplicates` |
| `FR-04` | Modular dbt transformations (`dbt build`) | Builds `dbt_staging` views and `dbt_marts` tables and passes all `75/75` checks offline | `test_export_bi_artifacts_hhi_and_dbt_build` |
| `FR-05` | Lakehouse BI & web exports (`infrapulse export-bi`) | Writes partitioned Bronze/Silver/Gold Parquet, 5 BI CSVs, `lineage_manifest.json`, and compact Gold web JSON (`summary.json`, `eda.json`, `stats.json`, `ml_risk.json`, `search_eval.json`, `projects.json`, `dq.json`) | `test_export_bi_artifacts_hhi_and_dbt_build` |
| `FR-06` | Evaluated AI triage (`infrapulse eval`, `triage`) | Deterministic zero-key offline mode plus optional Gemini/Ollama/Anthropic adapter; regression gate checks macro/weighted F1 against `eval/baseline.json` | `test_offline_eval_and_regression_gate`, `test_four_trigger_hitl_escalation_rules` |
| `FR-07` | Versioned FastAPI service (`/api/v1`) | Exposes health, readiness, KPIs, paginated project filters, DQ audit, triage, and review-queue resolution with RFC 7807 errors and checked-in `docs/openapi.json` | `test_fastapi_endpoints_rfc7807_and_review_workflow` |
| `FR-08` | Interactive portfolio web app (`web/`) | Five civic-ledger views (`Story`, `Overview`, `Projects`, `Data Quality`, `ML & AI Lab`) with Light/Dark theme toggle, deterministic faceted comboboxes across all `9,855` projects, and ISO 4217 currency formatting in the triage simulator | Playwright desktop + mobile E2E (`web/e2e/app.spec.ts`) |

## Non-functional requirements

- **Offline CI:** Every Python lint, typecheck, unit test, dbt build, AI eval regression check, and doc gate runs with zero internet access or API keys.
- **Accessibility:** WCAG 2.2 AA contrast ratios, skip-to-content link, semantic HTML landmarks, `44x44 px` minimum touch targets, `aria-sort`, and `prefers-reduced-motion` support per [DESIGN.md](../DESIGN.md).
- **Governance:** Strict `feat|fix|docs|chore/* -> dev -> main` branch promotion enforced by `tool/check_promotion_policy.sh`.
