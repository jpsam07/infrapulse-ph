## Context

InfraPulse PH follows a Two-Tier Execution Contract: Tier 1 runs `$0`, zero-daemon, and offline in CI; Tier 2 runs opt-in Docker Compose profiles for production cloud parity. A forensic audit identified four structural gaps:

1. **Serving split-brain:** `dbt/models/marts/` builds 9 tested models, but `export.py` and `api.py` query legacy `warehouse.py` views (`v_kpi_*`) and `silver_flood_projects`, while human-review resolutions never flow back to Gold.
2. **Blurred ML/AI boundaries:** `triage.py` defaults to regex rules yet presents them alongside AI metrics; `features.py` writes Delta snapshots consumed by zero models; `search.py` evaluates on 150 rows instead of all 9,855 contracts; `eda.py` lacks formal inferential statistics.
3. **Visualization and geospatial gaps:** Web charts use descriptive label titles without direct outlier annotations, and no normalized Philippine regional map exists despite PSGC and coordinate columns.
4. **Public documentation hygiene:** Public `docs/` contains private interview/walkthrough scripts, redundant summaries, stale counts, and outdated screenshots.

## Goals / Non-Goals

**Goals:**
- Establish `dbt` Gold marts and `obt_flood_control_serving` as the sole semantic serving layer for exports, FastAPI, BI, and ML.
- Close the human-in-the-loop (HITL) Reverse ETL loop from SQLAlchemy OLTP back into Gold overrides and active-learning evaluation files.
- Separate Rule-Based Heuristics, Classical Tabular ML, Offline Supervised NLP, Generative LLM Escalation, and Full-Corpus Hybrid Search with honest out-of-sample and out-of-time evaluations.
- Deliver conclusion-first visual storytelling, a normalized Philippine `Leaflet` regional map with spatial bias mitigation, and clean Diataxis public documentation.

**Non-Goals:**
- Requiring paid cloud services, paid API keys, GPU runtimes, or Docker daemons to pass Tier 1 CI.
- Generating synthetic project rows or synthetic evaluation labels.
- Keeping unwired container services in `docker-compose.yml` for checklist appearance.

## Decisions

- **Semantic serving and Reverse ETL ([ADR-0013](../../../../docs/adr/0013-dbt-gold-semantic-serving-and-closed-loop-feedback.md)):** Add `obt_flood_control_serving` and `gold_verified_work_type_overrides` in `dbt/models/marts/`. Cut over `export.py` and `api.py` to query governed `dbt` Gold models exclusively. Expose `infrapulse sync-feedback` to materialize resolved `human_review_queue` decisions into DuckDB Gold overrides and `eval/feedback_labels.jsonl`. Add `compact_and_vacuum()` in `lakehouse.py` and standardize `event_time`, `ingestion_time`, `process_time`, and `processing_time`. Right-size Tier 2 by adding `Apache Superset` to `--profile lakehouse`, focusing `--profile observability` on wired `Marquez`, `Prometheus`, and `OPA`, and removing unwired `Unity Catalog OSS` container theater.
- **Applied DS, ML, NLP, and LLM separation ([ADR-0014](../../../../docs/adr/0014-applied-ds-ml-nlp-llm-separation-and-honest-evals.md)):**
  - `src/infrapulse/stats.py` executes mix-rate decomposition, bootstrap 95% CIs, and Benjamini-Hochberg FDR permutation tests deterministically.
  - `src/infrapulse/ml_risk.py` consumes `features.py` Delta snapshots to predict Severe Schedule Delay Risk (`> 90 days late`) from strictly at-award features with an automated leakage unit test, chronological `<= 2023 -> 2024` out-of-time split, PR-AUC/ROC-AUC/Brier/ECE, subgroup slices, cost-matrix threshold `tau*`, per-contract SHAP/tree drivers, MLflow logging, and PSI/KS drift checks.
  - `src/infrapulse/triage.py` implements an explicit 3-tier ladder: Tier 0 Heuristic Rules, Tier 1 Offline Supervised NLP (`scikit-learn` TF-IDF + Calibrated Logistic Regression on held-out stratified split), and Tier 2 Pluggable LLM Adapter scoped to ambiguous/escalated contracts.
  - `src/infrapulse/search.py` evaluates BM25-only vs Dense-only vs Hybrid RRF (`k = 60`) across all 9,855 contracts.
- **Geospatial and storytelling:** Add `Leaflet` (`BSD-2-Clause`) with static official Philippine regional GeoJSON, an explicit interval classification toggle, and a paired sorted horizontal bar chart to prevent map area bias (NCR vs Region II/IV-A).
- **Public documentation:** Relocate personal interview/Loom/LinkedIn prep files to the private career repository before deletion, consolidate redundant docs into a strict Diataxis hierarchy, regenerate custom Light/Dark SVGs and Archify HTML diagrams (zero Mermaid), and capture fresh Playwright screenshots.

## Risks / Trade-offs

- **Offline bundle size and CI speed:** Adding `scikit-learn`, `scipy`, and `statsmodels` increases Python environment size slightly; keep models fast (`HistGradientBoostingClassifier` and sparse linear TF-IDF logistic regression) so full `pytest -v` stays under 20 seconds offline.
- **Chronological split sample balance:** Partial coverage in early years (`2018-2020`) and `2025` means the out-of-time test window (`2024`) must report exact support counts, confidence intervals, and subgroup slice floors rather than hiding small-sample slices.
- **GeoJSON payload weight:** Simplify Philippine regional polygons cleanly so `web/public/data/ph_regions.geojson` stays lightweight for `$0` GitHub Pages static delivery while preserving recognizable island-group boundaries.
