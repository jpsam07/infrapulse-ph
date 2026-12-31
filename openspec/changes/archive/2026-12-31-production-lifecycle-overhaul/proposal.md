## Why

InfraPulse PH currently builds 9 governed `dbt` Gold models (`46/46` tests including SCD Type 2 and cumulative contractor awards), yet `src/infrapulse/export.py` and `src/infrapulse/api.py` still query legacy `warehouse.py` views (`v_kpi_*`) and `silver_flood_projects`. Human-review resolutions in `human_review_queue` never flow back into Gold analytics or model evaluation, and Delta Lake tables lack compaction and snapshot-retention housekeeping.

On the analytical and applied-AI side, `src/infrapulse/triage.py` runs 30 hand-coded regex rules as its default classifier while `src/infrapulse/features.py` writes Delta-pinned Parquet snapshots consumed by zero ML models. `src/infrapulse/search.py` evaluates Tier 1 retrieval on 15 queries over a 150-row subset instead of the full 9,855-contract corpus, and `src/infrapulse/eda.py` omits formal inferential checks (mix-rate decomposition, bootstrap confidence intervals, permutation tests with false-discovery-rate control, and observational-vs-causal framing). Meanwhile, the web interface lacks conclusion-first chart titles and a normalized Philippine regional map, and public `docs/` contains private job-search notes, stale screenshots, and redundant files.

This change delivers a cohesive, right-sized, 100% FOSS end-to-end data engineering, applied data science, and data storytelling platform per [ADR-0013](../../../../docs/adr/0013-dbt-gold-semantic-serving-and-closed-loop-feedback.md) and [ADR-0014](../../../../docs/adr/0014-applied-ds-ml-nlp-llm-separation-and-honest-evals.md), while keeping Tier 1 (`$0`, offline, under 20 seconds in CI) fully wired end-to-end and pruning unwired container theater from Tier 2.

## What Changes

- **Serving semantic unification and closed-loop feedback (Phase B):**
  - Add `dbt/models/marts/obt_flood_control_serving.sql` (One Big Table serving model) and `dbt/models/marts/gold_verified_work_type_overrides.sql` (Reverse ETL reconciliation model).
  - Cut over `src/infrapulse/export.py` and `src/infrapulse/api.py` from legacy `warehouse.py` views to governed `dbt` Gold marts and `obt_flood_control_serving`.
  - Implement `infrapulse sync-feedback` to write resolved `human_review_queue` decisions back into Gold overrides and `eval/feedback_labels.jsonl`.
  - Add `compact_and_vacuum()` Delta Lake housekeeping in `src/infrapulse/lakehouse.py`, standardize four lifecycle timestamps (`event_time`, `ingestion_time`, `process_time`, `processing_time`), and wire `dlt` ingestion cleanly into the main pipeline contract.
  - Right-size `docker-compose.yml`: add `Apache Superset` to `--profile lakehouse`, tighten `--profile observability` (`Marquez`, `Prometheus`, `OPA`) to live telemetry, keep `PySpark` as opt-in `pytest -m spark`, and prune unwired container theater such as unwired `Unity Catalog OSS`.
- **Applied data science, classical ML, and honest 3-tier AI (Phase C):**
  - Add `src/infrapulse/stats.py` implementing deterministic mix-rate decomposition (Simpson's paradox guard), bootstrap 95% confidence intervals, permutation tests with Benjamini-Hochberg FDR control, and explicit observational-vs-causal confounder documentation.
  - Add `src/infrapulse/ml_risk.py` consuming Delta-pinned feature snapshots from `src/infrapulse/features.py` to predict Severe Schedule Delay Risk (`> 90 days late`) strictly from at-award features (verified by automated leakage tests), evaluated on a chronological out-of-time split (`<= 2023` train to `2024` test) against a region/work-type heuristic baseline with PR-AUC, ROC-AUC, Brier/ECE, subgroup slices, cost-matrix threshold `tau*`, per-contract SHAP/tree drivers, MLflow logging, and PSI/KS drift checks.
  - Upgrade `src/infrapulse/triage.py` and `src/infrapulse/eval.py` to an honest 3-tier ladder: Tier 0 Rule-Based Heuristic Baseline, Tier 1 Offline Supervised NLP (`scikit-learn` TF-IDF word + char n-grams + Calibrated Logistic Regression on a held-out stratified split), and Tier 2 Pluggable LLM Adapter scoped to ambiguous or escalated contracts.
  - Upgrade `src/infrapulse/search.py` and `eval/search_queries.jsonl` to benchmark BM25-only vs Dense-only vs Hybrid RRF (`k = 60`) across the full 9,855-contract corpus.
- **Data storytelling, geospatial mapping, public docs, and knowledge sync (Phases D, E, F):**
  - Upgrade `web/src/views/*` with conclusion-first "Tell, show, why" headlines, direct outlier annotations, zero baselines, freshness timestamps, a normalized Philippine regional map (`Leaflet` `BSD-2-Clause` + static official PH regional GeoJSON + paired sorted bar chart + interval toggle), and a 3-panel `ML & AI Lab` view; synchronize `notebooks/01_flood_control_story.py` and rebuild Marimo WASM `/notebook/`.
  - Relocate private career-prep documents out of public `docs/`, remove redundant/gimmicky docs, rebuild the public documentation suite under Diataxis (`README.md`, `docs/GETTING-STARTED.md`, `docs/ARCHITECTURE.md`, `docs/DESIGN-TRADEOFFS.md`, `docs/METHODOLOGY.md`, `docs/FINDINGS.md`), regenerate custom Light/Dark SVGs and Archify HTML diagrams (zero Mermaid), and capture fresh Playwright Light/Dark screenshots.
  - Sync immutable verification receipts to `.knowledge/raw/`, update `.knowledge/wiki/`, `conductor/*`, and `AGENTS.md` (keeping startup context under 500 lines), and sync public architecture notes plus interactive study lessons to the external knowledge vault.

## Capabilities

### New Capabilities
- `serving-semantic-unification-and-feedback`: Governed `dbt` Gold serving (`obt_flood_control_serving`), Reverse ETL human-review feedback (`gold_verified_work_type_overrides`, `infrapulse sync-feedback`), Delta compaction/vacuum, four standardized lifecycle timestamps, and right-sized Tier 2 serving with `Apache Superset`.
- `applied-ds-ml-nlp-llm-lifecycle`: Deterministic inferential statistics (`stats.py`), leakage-free chronological Classical Tabular ML (`ml_risk.py`) with SHAP drivers and PSI/KS drift, honest 3-tier work-type classification ladder (Tier 0 Heuristic, Tier 1 Supervised NLP, Tier 2 LLM escalation), and full-corpus 9,855-contract Hybrid Search evaluation.
- `storytelling-geospatial-and-public-docs`: Conclusion-first BI storytelling, normalized Philippine `Leaflet` choropleth with paired sorted bars, 3-panel `ML & AI Lab` and synced Marimo WASM notebook, Diataxis public documentation overhaul with fresh diagrams/screenshots, and verified `.knowledge/` + vault sync.

### Modified Capabilities
<!-- Existing archived spec requirements remain intact; Tier 2 governance profile is right-sized to actively wired services per ADR-0013. -->

## Impact

- **Python modules:** New `src/infrapulse/stats.py` and `src/infrapulse/ml_risk.py`; updates to `src/infrapulse/export.py`, `src/infrapulse/api.py`, `src/infrapulse/lakehouse.py`, `src/infrapulse/warehouse.py`, `src/infrapulse/features.py`, `src/infrapulse/triage.py`, `src/infrapulse/eval.py`, `src/infrapulse/search.py`, `src/infrapulse/eda.py`, `src/infrapulse/cli.py`, and `docs/openapi.json`.
- **dbt models:** New `dbt/models/marts/obt_flood_control_serving.sql` and `dbt/models/marts/gold_verified_work_type_overrides.sql`; updated schema and singular assertions in `dbt/models/marts/_marts__models.yml`.
- **Dependencies:** Adds OSI-approved FOSS `scipy`, `statsmodels`, and `scikit-learn` (plus lightweight exact tree attribution or `shap` if bundle size fits Tier 1) to `pyproject.toml`, and `leaflet` (`BSD-2-Clause`) + `@types/leaflet` to `web/package.json`.
- **Tier boundary and non-goals:** Default Tier 1 (`uv run pytest -v`, `dbt build`, `infrapulse eval*`, `npm run build`, Playwright E2E) remains 100% offline, `$0`, zero-daemon, zero API keys, and under 20 seconds for Python CI. Tier 2 Docker Compose (`--profile lakehouse`, `--profile observability`) remains strictly opt-in. Paid cloud accounts, synthetic data generation, and live LLM calls in CI are explicit non-goals.
