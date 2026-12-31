# Production lifecycle overhaul verification receipt (2026-12-31)

- **Scope:** Phases A through F of `production-lifecycle-overhaul` (`ADR-0013`, `ADR-0014`).
- **Semantic serving and Reverse ETL (Phase B):**
  - Added `dbt/models/marts/obt_flood_control_serving.sql`, `gold_verified_work_type_overrides.sql`, and `dbt/tests/assert_obt_matches_fact_centavos.sql`.
  - Cut over `src/infrapulse/export.py` and `src/infrapulse/api.py` to governed `dbt` Gold marts via `src/infrapulse/semantic.py` (`semantic_source: "dbt_gold_marts"`).
  - Added `infrapulse sync-feedback` Reverse ETL, Delta `compact_and_vacuum()`, 4 standardized lifecycle timestamps, wired `--use-dlt`, and right-sized `docker-compose.yml` (`Apache Superset` in `--profile lakehouse`, wired `--profile observability`, removed unwired `unity-catalog`).
  - `uv run dbt build --project-dir dbt --profiles-dir dbt`: `61/61 PASS`.
- **Applied DS, Classical Tabular ML, 3-tier classification, and full-corpus search (Phase C):**
  - Added `scipy==1.18.1`, `statsmodels==0.15.0`, `scikit-learn==1.10.0`.
  - `src/infrapulse/stats.py`: `2021-2022` to `2023-2024` mean cost mix-rate decomposition (`+PHP 10.53M` total = `+PHP 10.60M` rate `- PHP 0.07M` mix, residual `5.33e-15`, zero Simpson's reversal), bootstrap 95% CIs, Benjamini-Hochberg FDR permutation tests.
  - `src/infrapulse/ml_risk.py`: leakage-free at-award Severe Delay Risk (`> 90 days late`, chronological `<= 2023` train `7,463` -> `2024` test `2,353`): PR-AUC `0.0721 -> 0.2429` (`+0.1708` lift), ROC-AUC `0.8564`, Brier `0.0225`, ECE `0.0305`, economic threshold `tau* = 0.11` (`238` flagged / `10.11%`, `67.8%` recall, `PHP 9.30M` net value), additive per-contract drivers, PSI/KS drift, MLflow logging.
  - 3-tier work-type classification (`150` real contracts): Tier 0 Heuristic Rules (`0.9802` macro F1), Tier 1 Offline Supervised NLP (`0.8825` 5-fold OOF / `0.8706` 70/30 holdout, zero overlap), Tier 2 Pluggable LLM Adapter with prompt-injection guard.
  - Full-corpus Hybrid Search (`9,698` contracts, `15` queries): BM25 (`Recall@5 = 1.00`, `MRR = 0.8444`, `NDCG@5 = 0.8788`), Dense SVD-64 (`Recall@5 = 0.3333`), Hybrid RRF `k = 60` (`Recall@5 = 0.7667`, `MRR = 0.6340`, `NDCG@5 = 0.6550`).
- **Geospatial storytelling, ML & AI Lab UI, Diataxis docs, diagrams, and screenshots (Phases D and E):**
  - Normalized `Leaflet` (`BSD-2-Clause`) Philippine regional choropleth (`web/src/components/PhilippinesRegionalMap.tsx` + `web/public/geo/ph_regions.geojson`) with Quantile/Equal Interval toggle and paired sorted horizontal bar chart.
  - Upgraded `OverviewView.tsx` (Tell-Show-Why titles, direct scatter outlier labels, freshness timestamp, mix-rate callout) and `AiTriageView.tsx` (3-panel `ML & AI Lab`).
  - Backed up private career docs (`LOOM-WALKTHROUGH.md`, `INTERVIEW-PLAYBOOK.md`, `PORTFOLIO-CASE-STUDY.md`) to the private career-prep repository and pruned personal/redundant public docs.
  - Published Diataxis public docs (`README.md`, `docs/GETTING-STARTED.md`, `docs/ARCHITECTURE.md`, `docs/DESIGN-TRADEOFFS.md`, `docs/METHODOLOGY.md`, `docs/FINDINGS.md`), updated 12 Light/Dark SVGs, regenerated 2 Archify HTML diagrams (`validate`/`deliver`/`check`/`browser-check` PASS), and captured 10 fresh Light/Dark Playwright desktop screenshots (`story`, `overview`, `projects`, `dq`, `ml-ai-lab`).
