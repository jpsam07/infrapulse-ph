<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/repo-banner-dark.svg">
  <img src="docs/assets/brand/repo-banner-light.svg" alt="InfraPulse PH banner: 9,855 Philippine flood-control projects worth PHP 547.60B, 911 finished more than 30 days late, on a free open-source stack.">
</picture>

# InfraPulse PH

**Where did PHP 547.60 billion of Philippine flood-control money go, and did the work finish on time?** InfraPulse PH checks 9,855 public projects under 9,698 contracts and publishes the answers for citizens, journalists, and auditors.

**Scope:** The source lists only projects completed from July 2022 to May 2025, and was last edited in August 2025. Contracts that are not completed come from a second source, as of October 2025, and are shown apart ([ADR-0020](docs/adr/0020-compare-ongoing-contracts-with-their-original-due-date.md)).

- **911 projects finished more than 30 days late (9.25%).** The source's date window inflates this: 135 projects were due before it opened, so they appear only because they finished after their due date. Without them, the rate is 8.07%.
- **64.45% share one vague label.** 6,352 projects are filed as "Construction of Flood Mitigation Structure", and most of their descriptions do not name the structure either.
- **116 projects cost over 1% more than their approved budget.** Together they are worth PHP 6.07 billion. This is a signal to review, not proof of wrongdoing.

**[Open the live app](https://jpsam07.github.io/infrapulse-ph/)** | [Open interactive Marimo notebook](https://jpsam07.github.io/infrapulse-ph/notebook/) | [Read the findings](docs/FINDINGS.md)

Built by **Joaquin Paulo Samson**, data engineer working in Python, SQL, and dbt: [portfolio](https://jpsam07.github.io/) | [GitHub](https://github.com/jpsam07)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/screenshots/overview-dark.png">
  <img src="docs/assets/screenshots/overview-light.png" alt="InfraPulse PH Overview with total contract cost, a Philippine regional map with paired bars, and a rainfall versus spending chart.">
</picture>

## How it works

1. **Collect:** Python downloads the public contract, geography, and rainfall data and records a SHA-256 hash for each file.
2. **Check:** Seven data-quality rules quarantine broken rows and flag suspicious ones.
3. **Model:** DuckDB and dbt build the tables. Totals match the source to the centavo.
4. **Publish:** GitHub Pages serves a React app from static JSON, with no server and no running cost.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/diagrams/end-to-end-architecture-dark.svg">
  <img src="docs/assets/diagrams/end-to-end-architecture-light.svg" alt="Data flow from Philippine public datasets through checks, DuckDB and dbt tables, and evaluation to the API and static web app.">
</picture>

## What the models can and cannot do

| Model | Result | Limit |
|---|---|---|
| **Severe delay risk** (over 90 days late) | PR-AUC `0.2083` (95% interval `0.1304` to `0.3158`) vs `0.0907` for regional averages, on 2024 projects the model never saw | Only 59 severe delays in the test year. About 1 flag in 14 is correct, so it orders reviews and does not decide them |
| **Work-type rules** (6 classes) | Match `147` of `150` stored labels | Those labels follow the same keywords as the rules, so this is agreement, not accuracy. On [150 other contracts labeled blind by an AI model](eval/README.md), the rules score `89.3%` accuracy (95% interval `83.4%` to `93.3%`). No person has checked those labels |
| **Contract search** | BM25 finds the right contract in its top 5 for all 15 test queries | Hybrid search scored lower (`0.7667`), so BM25 is the default. Fifteen queries is a small test |

[docs/METHODOLOGY.md](docs/METHODOLOGY.md) explains the data splits, intervals, and assumptions.

## Core and optional parts

**Core, used by the live site:** Python, DuckDB, dbt, scikit-learn, React, and GitHub Actions.

<details>
<summary>Optional experiments, not needed for 9,855 rows</summary>

Delta Lake, PySpark, Dagster, PostgreSQL with pgvector, MLflow, Superset, Marquez, and Prometheus run locally to test how the design would extend to larger data. [docs/DESIGN-TRADEOFFS.md](docs/DESIGN-TRADEOFFS.md) explains each choice.

```bash
make lakehouse-up       # Postgres 17 + pgvector, Dagster, MLflow OSS, Apache Superset, FastAPI
make observability-up   # Adds Marquez (OpenLineage) and Prometheus
make spark-test         # Bounded local PySpark batch + Structured Streaming parity
```

</details>

## My decisions

- **Plain keyword search over hybrid search.** Hybrid search sounded more advanced, but it found the right contract less often (`0.77` against `1.00` on 15 test queries). I kept it as an experiment ([ADR-0015](docs/adr/0015-point-in-time-evaluation-and-bm25-default.md)).
- **A lower model score I could defend.** The first delay model used information it would not have had when a contract started. Fixing that cut its score (PR-AUC) from `0.2429` to `0.2083`, and I published the lower number ([ADR-0015](docs/adr/0015-point-in-time-evaluation-and-bm25-default.md)).
- **Removing tools nothing used.** I took out SeaweedFS, OpenTofu, and OPA because no part of the project depended on them ([ADR-0019](docs/adr/0019-remove-seaweedfs-opentofu-and-opa.md)).

**What I got wrong:** I first reported that 55.66% of projects finished late. Most of those (4,269) were dated exactly one day after target, which looks like a recording habit. The headline now counts only delays over 30 days: 9.25% ([ADR-0016](docs/adr/0016-one-day-schedule-tolerance.md)).

## How this was built, and what was wrong at first

I built this with AI coding agents that work from [AGENTS.md](AGENTS.md) and written specs. Reviews of the first release also found these problems, now fixed:

- Work-type scores were presented as accuracy when the labels followed the same rules. They are now called agreement.
- Thin early years were blamed on "partial public reporting", and project rows were called contracts. The cause is the source's completion window, and there are 9,698 contracts ([ADR-0017](docs/adr/0017-completion-window-and-project-grain.md)).
- The regional map used hand-drawn shapes. It now uses official boundaries.

## Real public data sources and licenses

1. **BetterGov.PH Flood-Control Projects CSV** (`bettergovph/bettergov`, MIT License; public DPWH / `sumbongsapangulo.ph` records)
2. **PSA PSGC Regions and Provinces API** (`psgc.gitlab.io/api`, official Philippine Standard Geographic Code)
3. **Open-Meteo Historical Weather Archive API** (`archive-api.open-meteo.com`, CC BY 4.0)
4. **Region boundaries** ([geoBoundaries](https://www.geoboundaries.org/), from NAMRIA, PSA, and OCHA, CC BY 3.0 IGO), simplified by [tool/build_region_boundaries.py](tool/build_region_boundaries.py)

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

## Documentation map (Diataxis)

- **Tutorials:** [docs/GETTING-STARTED.md](docs/GETTING-STARTED.md) (5-minute domain and local setup walkthrough) | [interactive Marimo notebook](https://jpsam07.github.io/infrapulse-ph/notebook/) ([source](notebooks/01_flood_control_story.py))
- **How-to guides:** [docs/RUNBOOK.md](docs/RUNBOOK.md) (refresh, incident recovery, Docker profiles) | [docs/GIT-WORKFLOW.md](docs/GIT-WORKFLOW.md) (branch promotion policy) | [SECURITY.md](SECURITY.md) (reporting and exposure)
- **Explanations:** [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (system design and running costs) | [docs/DESIGN-TRADEOFFS.md](docs/DESIGN-TRADEOFFS.md) (engineering tradeoffs and production-readiness gates) | [docs/METHODOLOGY.md](docs/METHODOLOGY.md) (EDA, statistical inference, ML/NLP/LLM separation, geospatial honesty) | [docs/FINDINGS.md](docs/FINDINGS.md) (frozen civic analytical brief) | [docs/adr/README.md](docs/adr/README.md) (`19` ADRs)
- **Reference:** [PRODUCT.md](PRODUCT.md) | [CAPABILITY-MAP.md](CAPABILITY-MAP.md) | [DESIGN.md](DESIGN.md) | [GLOSSARY.md](GLOSSARY.md) | [docs/DATA.md](docs/DATA.md) | [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) | [docs/SOURCE_TO_TARGET_MAPPING.md](docs/SOURCE_TO_TARGET_MAPPING.md) | [docs/BRD-FRD.md](docs/BRD-FRD.md) | [docs/openapi.json](docs/openapi.json) | [eval/README.md](eval/README.md) | [CHANGELOG.md](CHANGELOG.md)

## License

The code is available under the [MIT License](LICENSE). The datasets keep the licenses listed above.
