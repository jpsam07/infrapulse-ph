## Phase A: Alignment, OpenSpec, ADRs, and glossary (`feat/phase-a-openspec-and-adrs`)

- [x] A.1 Install `dagster-io/skills@dagster-expert` globally and create branch `feat/phase-a-openspec-and-adrs` off `dev`.
- [x] A.2 Author OpenSpec change proposal, design, capability specs, and tasks under `openspec/changes/production-lifecycle-overhaul/`.
- [x] A.3 Author `docs/adr/0013-dbt-gold-semantic-serving-and-closed-loop-feedback.md`, `docs/adr/0014-applied-ds-ml-nlp-llm-separation-and-honest-evals.md`, update `docs/adr/README.md`, and add plain-English terms to `GLOSSARY.md`.
- [x] A.4 Validate Phase A with `openspec validate --all --strict`, `bash tool/check_docs.sh`, and `bash tool/check_promotion_policy.sh`, then pause for human review and commit approval.

## Phase B: Serving semantic unification and closed-loop feedback (`feat/serving-semantic-unification`)

- [x] B.1 Add `dbt/models/marts/obt_flood_control_serving.sql`, `dbt/models/marts/gold_verified_work_type_overrides.sql`, and schema/singular assertions in `dbt/models/marts/_marts__models.yml`.
- [x] B.2 Cut over `src/infrapulse/export.py` and `src/infrapulse/api.py` from legacy `warehouse.py` views to governed `dbt` Gold marts and `obt_flood_control_serving`, and add `infrapulse sync-feedback` Reverse ETL write-back to Gold overrides and `eval/feedback_labels.jsonl`.
- [x] B.3 Add Delta Lake `compact_and_vacuum()` housekeeping in `src/infrapulse/lakehouse.py`, standardize four lifecycle timestamps (`event_time`, `ingestion_time`, `process_time`, `processing_time`), wire `dlt` ingestion into the main pipeline contract, and right-size `docker-compose.yml` (`Apache Superset` in `--profile lakehouse`, wired `--profile observability`, prune unwired container theater).
- [x] B.4 Add `tests/test_serving_semantic_and_feedback.py` and verify with `uv run ruff check .`, `uv run mypy src`, `uv run pytest -v`, and `uv run dbt build --project-dir dbt --profiles-dir dbt`.

## Phase C: Applied DS, classical tabular ML, 3-tier classification, and full-corpus search (`feat/ds-ml-ai-lifecycle`)

- [x] C.1 Verify OSI-approved FOSS versions/licenses for `scipy`, `statsmodels`, and `scikit-learn` (plus attribution support), record raw receipt under `.knowledge/raw/architecture/`, and update `pyproject.toml` and `uv.lock`.
- [x] C.2 Implement `src/infrapulse/stats.py` (mix-rate decomposition, bootstrap 95% CIs, permutation tests with Benjamini-Hochberg FDR, observational-vs-causal confounder documentation) and wire into `src/infrapulse/eda.py` and Gold JSON exports (`stats.json`).
- [x] C.3 Implement `src/infrapulse/ml_risk.py` consuming `features.py` Delta-pinned snapshots for leakage-free Severe Schedule Delay Risk (`> 90 days late`) with chronological `<= 2023 -> 2024` split, Heuristic vs ML PR-AUC/ROC-AUC/Brier/ECE, subgroup slices, cost-matrix threshold `tau*`, per-contract SHAP/tree drivers, MLflow logging, and PSI/KS drift checks; expose CLI `infrapulse eval-ml` and `/api/v1/ml/*` endpoints.
- [x] C.4 Upgrade `src/infrapulse/triage.py` and `src/infrapulse/eval.py` to the honest 3-tier classification ladder (Tier 0 Heuristic Rules, Tier 1 Offline Supervised NLP on held-out stratified split, Tier 2 Pluggable LLM Adapter for ambiguous/escalated rows) and upgrade `src/infrapulse/search.py` + `eval/search_queries.jsonl` to full 9,855-contract corpus evaluation (BM25 vs Dense vs RRF).
- [x] C.5 Add `tests/test_stats_and_ml_risk.py` and `tests/test_three_tier_classification_and_search.py` (including automated temporal leakage test and prompt-injection guard) and verify with `uv run ruff check .`, `uv run mypy src`, `uv run pytest -v`, `uv run infrapulse eval --check-baseline eval/baseline.json`, `uv run infrapulse eval-ml --check-baseline eval/ml_baseline.json`, and `uv run infrapulse eval-search --check-baseline eval/search_baseline.json`.

## Phase D: Storytelling, geospatial mapping, and interactive UI/notebook (`feat/storytelling-geospatial-ui`)

- [x] D.1 Apply conclusion-first "Tell, show, why" titles, direct outlier labels, zero baselines, freshness timestamps, and correlation-vs-causation badges across `web/src/views/*`.
- [x] D.2 Add normalized Philippine regional map using `Leaflet` (`BSD-2-Clause`) + `web/public/data/ph_regions.geojson`, interval classification toggle, and paired sorted horizontal bar chart for map-area-bias control.
- [x] D.3 Upgrade `AiTriageView.tsx` into `ML & AI Lab` (Classical Tabular ML, 3-Tier Work-Type Classification, Full-Corpus Hybrid Search), synchronize `notebooks/01_flood_control_story.py`, rebuild `/notebook/` via `uv run infrapulse export-notebook`, and verify `cd web && npm run build && npx playwright test` (desktop/mobile + `@axe-core/playwright` WCAG 2.2 AA).

## Phase E: Public documentation overhaul, diagrams, and fresh screenshots (`docs/public-repo-overhaul`)

- [x] E.1 Relocate private career-prep docs (`docs/LOOM-WALKTHROUGH.md`, `docs/INTERVIEW-PLAYBOOK.md`, `docs/PORTFOLIO-CASE-STUDY.md`) to the private career repo and confirm backup copies exist before removing personal/redundant/gimmicky docs from `infrapulse-ph`.
- [x] E.2 Rebuild Diataxis public docs (`README.md`, `docs/GETTING-STARTED.md`, `docs/ARCHITECTURE.md` with Cloud Equivalence & Operating Cost, `docs/DESIGN-TRADEOFFS.md`, `docs/METHODOLOGY.md`, `docs/FINDINGS.md`, synced reference docs) with full plain-English prose verification.
- [x] E.3 Regenerate custom Light/Dark SVGs (`docs/assets/diagrams/`) and interactive Archify HTML explorers (`web/public/diagrams/`, zero Mermaid), capture fresh Light/Dark Playwright screenshots (`docs/assets/screenshots/`), and verify `bash tool/check_docs.sh`.

## Phase F: Context engineering, Karpathy wiki, Obsidian vault, and `/teach` sync (`chore/vault-and-teach-sync`)

- [x] F.1 Save immutable verification receipts in `.knowledge/raw/`, update `.knowledge/wiki/`, `index.md`, `log.md`, `conductor/*`, and `AGENTS.md` (startup context strictly under 500 lines), archive OpenSpec change, and verify with `check_evidence.py`, `bash tool/check_docs.sh`, and `openspec validate --all --strict`.
- [x] F.2 Update `/Users/joaquinsamson/Dev/tech-resources/vault/foss-stacks/stacks/infrapulse-ph-two-tier-lakehouse.md` (Obsidian Flavored Markdown, public-only) and author 3 interactive Tufte `/teach` lessons + printable reference cheat sheets + learning records in `/Users/joaquinsamson/Dev/tech-resources/vault/study/`.
