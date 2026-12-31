<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/repo-banner-dark.svg">
  <img src="docs/assets/brand/repo-banner-light.svg" alt="InfraPulse PH civic-ledger banner summarizing 9,855 validated Philippine flood-control contracts worth PHP 547.60B, governed dbt Gold marts, leakage-free tabular ML, and a 100 percent free open-source stack.">
</picture>

# InfraPulse PH

**Open-source Philippine flood-control data platform uniting a governed `dbt-duckdb` lakehouse, exact `DECIMAL(18,2)` financial reconciliation, inferential statistics, leakage-free tabular ML, an honest 3-tier work-type classification ladder, full-corpus hybrid search, and a dual-theme geospatial civic ledger on a `$0` FOSS stack.**

InfraPulse PH audits **9,855 real Philippine DPWH flood-control contracts** worth **PHP 547.60 billion** (`2018` to `2025`) against official PSA geographic codes and Open-Meteo historical rainfall with **0.00 PHP centavo drift**. Tier 1 runs 100% offline in under 15 seconds (`$0/month` on GitHub Pages); opt-in Tier 2 Docker Compose adds `SeaweedFS`, `PostgreSQL 17 + pgvector`, `Dagster`, `MLflow OSS`, `Apache Superset`, `Marquez`, `OPA`, and `Prometheus`, plus bounded local `PySpark` parity (`pytest -m spark`).

- **Live civic-ledger web app:** [https://jpsam07.github.io/infrapulse-ph/](https://jpsam07.github.io/infrapulse-ph/) (zero login, Light and Dark modes, WCAG 2.2 AA).
- **Live browser-executed Marimo WASM notebook:** [https://jpsam07.github.io/infrapulse-ph/notebook/](https://jpsam07.github.io/infrapulse-ph/notebook/) (interactive Apache ECharts + visible Python code).
- **New to Philippine flood-control data or this repo?** Follow the 5-minute tutorial in [docs/GETTING-STARTED.md](docs/GETTING-STARTED.md).
- **Want the civic analytical findings directly?** Read [docs/FINDINGS.md](docs/FINDINGS.md).
- **Interactive architecture explorers:** Open [end-to-end-dataflow.html](web/public/diagrams/end-to-end-dataflow.html) or [warehouse-erd.html](web/public/diagrams/warehouse-erd.html) in any browser.

## Interactive civic-ledger preview

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/screenshots/overview-dark.png">
  <img src="docs/assets/screenshots/overview-light.png" alt="InfraPulse PH Overview displaying PHP 547.60B awarded contract cost across 9,855 projects, normalized Leaflet Philippine regional choropleth with paired sorted bars, mix-rate inferential callout, and rainfall versus regional spend scatter plot.">
</picture>

*Dual-theme WCAG 2.2 AA civic ledger (`Warm Stone Paper` light mode and `Archival Warm Slate` dark mode) across five views: `Story`, `Overview` (with normalized `Leaflet` regional choropleth), `Projects` (cross-filtered ARIA comboboxes), `Data Quality`, and `ML & AI Lab`.*

## Verified analytical and ML receipts

- **Data integrity and financial reconciliation:** `9,855` contracts (`2,409` unique contractors, `PHP 547.60B`) reconciled to `0.00 PHP` centavo drift across `DECIMAL(18,2)` DuckDB and `dbt` Gold marts (`61/61` dbt checks passing). `770` contracts exceed the legal `ABC` ceiling (`116` by `> +1%`, led by `22JA0038` at `+7.72%` and `23I00087` at `+3.26%`), `666` omit municipality, `60` fail PSA PSGC province-to-region mapping (`24EE0036`), and `5,483` (`55.66%`) finished late (up to `+1,628` days on `18EB0118`).
- **Statistical inference (zero Simpson's reversal):** Decomposing the `+PHP 10.53M` mean contract cost rise from `2021-2022` (`PHP 49.24M`) to `2023-2024` (`PHP 59.77M`) across Joint Venture vs Solo contractors attributes `+PHP 10.60M` to within-group rate increases and `-PHP 0.07M` to mix shift (identity residual `5.33e-15`). National HHI is competitive (`28.99`), while 4 local markets (`>= 20` projects) cross `2,500` (`MUNTINLUPA CITY` `3,055.6`, `APAYAO` `2,834.0`, `IFUGAO` `2,570.1`, `LAS PIÑAS CITY` `2,530.8`).
- **Classical Tabular ML (leakage-free at-award delay risk):** Predicting severe schedule delay (`> 90 days late`) using strictly at-award features on a chronological out-of-time split (`<= 2023` train `7,463` rows -> `2024` test `2,353` rows), a calibrated `HistGradientBoostingClassifier` improves PR-AUC from `0.0721` (region/work-type heuristic) to `0.2429` (`+0.1708` lift, ROC-AUC `0.8564`, Brier `0.0225`, ECE `0.0305`). At economic threshold `tau* = 0.11`, auditing `10.11%` of contracts (`238` rows) captures `67.8%` of severe delays (`PHP 9.30M` expected net audit value) with per-contract additive drivers and PSI/KS drift checks.
- **Honest 3-tier work-type classification and Reverse ETL:** `64.45%` of contracts (`6,352`) carry one vague DPWH label (`Construction of Flood Mitigation Structure`). InfraPulse PH separates **Tier 0 Heuristic Rules** (`0.9802` macro F1 on 150 labeled rows), **Tier 1 Offline Supervised NLP** (TF-IDF + Calibrated Logistic Regression scoring `0.8825` 5-fold OOF / `0.8706` 70/30 holdout macro F1 with zero train-test overlap), and **Tier 2 Pluggable LLM Adapter** (strictly for ambiguous/escalated rows, guarded against prompt injection). Resolved human reviews sync back into `dbt` Gold (`gold_verified_work_type_overrides`) and `eval/feedback_labels.jsonl`.
- **Full-corpus Hybrid Search (`9,698` contracts):** Evaluates lexical BM25 (`Recall@5 = 1.00`, `MRR = 0.8444`), dense TF-IDF SVD-64 (`Recall@5 = 0.3333`), and Hybrid RRF `k = 60` (`Recall@5 = 0.7667`, `MRR = 0.6340`) over the full contract ledger so lexical vs semantic tradeoffs stay transparent.

## Architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/diagrams/end-to-end-architecture-dark.svg">
  <img src="docs/assets/diagrams/end-to-end-architecture-light.svg" alt="Five-stage open-source data engineering and applied ML/AI architecture from Philippine public datasets through ODCS/Pydantic contracts, DuckDB and dbt-duckdb Gold marts, statistical and ML evaluation, to Reverse ETL, FastAPI, Superset, and static React/Leaflet/ECharts civic ledger.">
</picture>

Every export, API endpoint, ML feature snapshot, and UI view reads from one governed semantic layer: `dbt-duckdb` Gold marts and `obt_flood_control_serving`. Resolved human-review overrides flow back from the SQLAlchemy OLTP queue (`human_review_queue`) into `gold_verified_work_type_overrides` via `infrapulse sync-feedback`.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the complete 5-stage Data Engineering Lifecycle, DS/ML/AI architecture, and Cloud-to-FOSS equivalence with monthly operating cost estimates.

## Real public data sources and licenses

1. **BetterGov.PH Flood-Control Projects CSV** (`bettergovph/bettergov`, MIT License; public DPWH / `sumbongsapangulo.ph` records)
2. **PSA PSGC Regions and Provinces API** (`psgc.gitlab.io/api`, official Philippine Standard Geographic Code)
3. **Open-Meteo Historical Weather Archive API** (`archive-api.open-meteo.com`, CC BY 4.0)

## Quick start

### 1. Run the offline verification suite (zero API keys, zero network)

```bash
uv sync
make verify
```

### 2. Refresh the full pipeline, dbt Gold marts, and BI/ML/web exports

```bash
uv run infrapulse fetch
make full-refresh
uv run infrapulse eval --check-baseline eval/baseline.json
uv run infrapulse eval-ml --check-baseline eval/ml_baseline.json
uv run infrapulse eval-search --check-baseline eval/search_baseline.json
```

### 3. Launch the interactive civic-ledger web app and WASM notebook

```bash
uv run infrapulse export-notebook
cd web && npm install && npm run dev
```

### 4. Start Tier 2 local lakehouse and BI services (optional Docker Compose)

```bash
make lakehouse-up       # SeaweedFS, Postgres 17 + pgvector, Dagster, MLflow OSS, Apache Superset, FastAPI
make observability-up   # Adds Marquez (OpenLineage), OPA, and Prometheus
make spark-test         # Bounded local PySpark batch + Structured Streaming parity
```

## Documentation map (Diataxis)

- **Tutorials:** [docs/GETTING-STARTED.md](docs/GETTING-STARTED.md) (5-minute domain and local setup walkthrough) | [notebooks/01_flood_control_story.py](notebooks/01_flood_control_story.py) (interactive Marimo EDA notebook)
- **How-to guides:** [docs/RUNBOOK.md](docs/RUNBOOK.md) (refresh, incident recovery, Docker profiles) | [docs/GIT-WORKFLOW.md](docs/GIT-WORKFLOW.md) (branch promotion policy)
- **Explanations:** [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (5-stage DE + ML/AI lifecycle, Cloud-to-FOSS equivalence, FinOps TCO) | [docs/DESIGN-TRADEOFFS.md](docs/DESIGN-TRADEOFFS.md) (engineering tradeoffs and production scorecard) | [docs/METHODOLOGY.md](docs/METHODOLOGY.md) (EDA, statistical inference, ML/NLP/LLM separation, geospatial honesty) | [docs/FINDINGS.md](docs/FINDINGS.md) (frozen civic analytical brief) | [docs/adr/README.md](docs/adr/README.md) (`14` ADRs)
- **Reference:** [PRODUCT.md](PRODUCT.md) | [CAPABILITY-MAP.md](CAPABILITY-MAP.md) | [DESIGN.md](DESIGN.md) | [GLOSSARY.md](GLOSSARY.md) | [docs/DATA.md](docs/DATA.md) | [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) | [docs/SOURCE_TO_TARGET_MAPPING.md](docs/SOURCE_TO_TARGET_MAPPING.md) | [docs/BRD-FRD.md](docs/BRD-FRD.md) | [docs/openapi.json](docs/openapi.json) | [eval/README.md](eval/README.md) | [CHANGELOG.md](CHANGELOG.md)
