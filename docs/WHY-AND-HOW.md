# Why and how: InfraPulse PH system design guide

InfraPulse PH solves three concrete data-engineering and public-analytics problems across **9,855 real Philippine DPWH flood-control contracts** (**PHP 547.60 billion**, 2018 to 2025): broken raw spreadsheets, unmeasured climate-to-spend alignment, and a 64.5% generic work-type label wall.

- **New to Philippine flood-control data or data engineering?** Read [docs/START-HERE.md](START-HERE.md) first, or open the [live Marimo WASM notebook](https://jpsam07.github.io/infrapulse-ph/notebook/) (source in [notebooks/01_flood_control_story.py](../notebooks/01_flood_control_story.py)).
- **Preparing for a live interview?** Use the spoken scripts, recruiter-vs-staff translation cards, and 16 tough follow-up drills in [docs/INTERVIEW-PLAYBOOK.md](INTERVIEW-PLAYBOOK.md).
- **Need a one-sentence term definition?** Check [GLOSSARY.md](../GLOSSARY.md).

## 1. Purpose, name, and real-world business problem

### Meaning behind the name InfraPulse PH

- **Infra:** Philippine public infrastructure, grounded in `9,855` Department of Public Works and Highways (DPWH) flood-control contracts worth `PHP 547.60B`.
- **Pulse:** Ongoing checks on three vital signs: *data integrity* (a 6-rule data quality gate and quarantine), *fiscal health* (awarded contract cost vs. legal budget ceiling and contractor market share), and *climate alignment* (regional spending vs. historical rainfall).
- **PH:** Built on official Philippine public references: DPWH project ledgers, Philippine Statistics Authority (PSA) PSGC geographic codes, and PAGASA's `50 mm/day` heavy-rainfall benchmark.

### Three real-world problems this platform solves

Public infrastructure portals publish raw spreadsheets that silently distort analysis unless engineered properly:

1. **Silent date, geography, and budget defects:** In `data/raw/bettergov_flood_control.csv`, a single real contract (`24EE0036`) mixes three incompatible date formats (`05/20/2024`, `1734652800000`, and `2024-12-11`) and tags a project in **Roxas, Palawan** (Region IV-B) as `Province = ISABELA` (which belongs to Region II). Across the full ledger, `666` rows leave the municipality blank or `N/A`, `60` rows contradict official PSA PSGC province-to-region mappings, and `770` rows report an awarded cost above the legal Approved Budget for the Contract (`ABC`).
2. **Unchecked rainfall-to-budget alignment:** Citizens and planners want to know whether flood-control funds match regional rainfall. Joining financial contracts to `11,688` Open-Meteo daily rainfall rows across 8 hubs (2021 to 2024) reveals real nuances, such as **Region XI** averaging `3,666 mm/year` (`PHP 20.53B` spent) while **Region III** averaged `2,282 mm/year` (`PHP 97.30B` spent across flat, flood-prone river basins).
3. **Generic work-type labels (`64.5%` skew):** Exactly `6,352` of `9,855` contracts share one catch-all DPWH label (`Construction of Flood Mitigation Structure`). Without evaluated text classification and human review, nobody can tell how much funding paid for pumping stations and drainage versus revetments, floodwalls, dredging, slope protection, or dikes.

## 2. Stakeholder value matrix

| Audience | What they care about | Concrete proof in InfraPulse PH |
|---|---|---|
| **Beginners and civic readers** | Understanding what the data means without needing SQL or engineering jargon | Plain-English onboarding ([docs/START-HERE.md](START-HERE.md)), interactive Marimo EDA story (`notebooks/01_flood_control_story.py`), and instant browser filtering over `9,855` contracts |
| **Developers** | Clean module boundaries, one-command setup, strict typing, offline tests | `uv` lockfile, `ruff` + `mypy` + `pytest` offline suite, `dbt-duckdb` tests, Docker Compose, clear module DAG in [CAPABILITY-MAP.md](../CAPABILITY-MAP.md) |
| **Tech leads and staff engineers** | Failure handling, explicit tradeoffs, honest scale limits, governance | Pre-Bronze schema-drift gate (`SchemaDriftError`), transactional idempotent upserts, quarantine vs. hygiene split, 7 ADRs (`0001` to `0007`), Cloud-to-OSS matrix, and the production scorecard below |
| **Hiring managers and recruiters** | End-to-end ownership, business problem framing, verifiable receipts | Real `PHP 547.60B` dataset (zero synthetic rows), `0.9802` macro F1 offline eval, WCAG 2.2 AA Light/Dark web app with Playwright E2E, and automated CI/CD |

## 3. Architectural decisions (4-rung comprehension ladder)

Every core choice below follows the same four steps: plain-English meaning, a real example from this repository, technical mechanism with rejected options, and what changes at 100M-row scale.

### Decision 1: DuckDB + partitioned Parquet instead of PostgreSQL, BigQuery, or Spark

- **In plain English:** We need a fast analytics engine that summarizes thousands of financial and weather rows in milliseconds, costs `$0` to run, and does not force every contributor to install a database server or enter a credit card.
- **Real example:** Querying all `9,855` contracts and `11,688` weather rows to compute regional spend shares and contractor market concentration (`HHI = 28.99`) finishes in single-digit milliseconds inside one portable file (`data/warehouse/infrapulse.duckdb`).
- **How it works and alternatives rejected:** `src/infrapulse/warehouse.py` runs Bronze, Silver, and Gold SQL inside DuckDB, and `src/infrapulse/export.py` writes Hive-partitioned Parquet files under `data/exports/{bronze,silver,gold}/`.

| Option | Strengths | Why rejected (or when to switch) |
|---|---|---|
| **DuckDB + Parquet (Chosen)** | Fast columnar analytics, `$0` cost, offline CI, native Parquet export | Single-node writer; switch when concurrent multi-team writes or multi-TB tables arrive |
| **PostgreSQL** | Strong transactional concurrency and role permissions | Requires running a database daemon in local dev/CI; row storage is slower for analytical scans |
| **BigQuery / Snowflake** | Serverless cloud scale | Requires paid cloud accounts, violating the `$0` free OSS guardrail |
| **Apache Spark** | Petabyte distributed compute | Heavy JVM and cluster overhead for a dataset under 50 MB |

- **Failure mode and scale-out path:** DuckDB allows only one writer at a time. At `100M+` rows or multi-team concurrent writes, keep the exact same `dbt/` SQL models and Parquet layout, point `dbt/profiles.yml` to Snowflake, BigQuery, ClickHouse, or Trino, and move `data/exports/` to S3 or GCS with Apache Iceberg.

### Decision 2: Medallion (Bronze / Silver / Gold) + Star Schema instead of One Big Table (OBT)

- **In plain English:** Keep raw receipts in one room (**Bronze**), clean and verify individual records in a second room (**Silver**), and build summary tables in a third room (**Gold**). Inside Gold, keep contracts and daily weather in separate fact tables so combining them never accidentally multiplies money.
- **Real example (the 366x fan-out proof):** On Region III's 2024 contracts (leap year = 366 days), summing `fact_flood_projects` directly gives **`524` rows = `PHP 35.25 billion`**. Joining those exact contracts straight to `fact_weather_daily` in a flat One Big Table produces **`191,784` rows = `PHP 12,901.84 billion` (`PHP 12.90 trillion`)**, inflating real public spending by `366x`.
- **How it works and alternatives rejected:** Gold separates `fact_flood_projects` (1 row per `global_id`) from `fact_weather_daily` (1 row per `region_key` + `weather_date`), joined via shared dimensions (`dim_location_psgc`, `dim_contractor`, `dim_date`). Views like `v_kpi_rainfall_vs_spend` aggregate rainfall to one row per region-year *before* joining to regional spend. A single One Big Table is simpler to browse in Excel, but mixing project grain with daily weather grain makes financial totals dangerously easy to double-count.
- **Failure mode and recovery:** If a pipeline crashes midway after Bronze loads, `meta_pipeline_runs` marks the run `FAILED`, Silver remains untouched at its last committed transaction, and re-running `infrapulse build --batch-id <id>` clears only that batch in Bronze and upserts Silver by `global_id` with zero duplicates (`test_failure_and_idempotent_rerun_produces_zero_duplicates`).

### Decision 3: Splitting blocking Quarantine from non-blocking Hygiene Flags

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/dq-and-hitl-flow-dark.svg">
  <img src="assets/diagrams/dq-and-hitl-flow-light.svg" alt="Decision flowchart showing the 6-rule Data Quality Gate routing blocking errors to quarantine and valid rows to Silver, followed by the 6-class AI triage classifier and 4-trigger human-review escalation policy.">
</picture>

- **In plain English:** Treat broken math differently from real-world audit red flags. Delete or block a row only when it breaks basic arithmetic; keep real-world public-finance anomalies visible with clear warning tags.
- **Real example:** A missing ID, duplicate `GlobalID`, negative cost, or completion date before start date breaks totals, so it stops in `quarantine_projects` with its verbatim `raw_payload` JSON. By contrast, contract `23I00087` (`PHP 110.97M` vs. `PHP 107.47M` ABC, `+3.26%`) and `24EE0036` (Roxas, Palawan tagged as Isabela) are genuine civic audit signals. Dropping all `770` over-ABC rows or `60` PSGC mismatches would erase billions of pesos from public scrutiny.
- **How it works and alternatives rejected:** Blocking `ERROR` rules isolate rows before Silver. Non-blocking `WARN` and `INFO` rules promote the row with explicit boolean columns (`has_psgc_region_mismatch`, `has_missing_municipality`) and write audit rows to `dq_findings`. Rejecting every imperfect row (strict drop-all) would silently underreport national spending; accepting everything without flags (load-all) would corrupt KPIs.
- **Failure mode and SLA protection:** ADR-0002 SLA gates fail the build under `--enforce-sla` if `quarantine_rate_pct > 5.0%` or `silver_rows < 1`, and emit warnings if `psgc_region_province_mismatch > 2.0%` or `cost_exceeds_abc > 10.0%`.

### Decision 4: Pairing Python `warehouse.py` with `dbt-duckdb`

- **In plain English:** Use Python where Python shines (checking file fingerprints, catching missing CSV columns, saving rejected rows as raw JSON, and handling crashes) and use SQL (`dbt-duckdb`) where SQL shines (clean modular analytics tables, automated table tests, and data lineage).
- **Real example:** Before DuckDB loads a single row, `contracts.py` checks `REQUIRED_BETTERGOV_COLUMNS` and raises `SchemaDriftError` if a header disappeared. Once Silver is loaded safely, `dbt build` runs `6` modular SQL models (`dbt_staging`, `dbt_marts`) and `21` automated tests (including `assert_positive_contract_costs.sql` and `assert_regional_share_sums_to_100.sql`).
- **How it works and alternatives rejected:** Pure Python hides SQL lineage and skips standard analytics-engineering practices; pure `dbt` cannot check CSV headers before ingestion or write verbatim raw JSON into a quarantine dead-letter table inside a transactional catch block.
- **Scale-out path:** Keep the `dbt/` project untouched when moving to a cloud warehouse; replace only `fetch.py` and Bronze landing with cloud ingestion (such as S3 + Airbyte/dlt + Airflow/Dagster).

### Decision 5: Pydantic v2 + DuckDB SQL assertions instead of Great Expectations or Soda

- **In plain English:** Validate incoming files and SQL tables with lightweight, strictly typed Python models and plain SQL queries instead of installing a heavy enterprise quality framework.
- **Real example:** `ProvenanceManifest` in `src/infrapulse/contracts.py` rejects any malformed 64-character SHA-256 digest before ingestion (`test_provenance_manifest_contract_validates_and_rejects_bad_hash`), and every build writes a permanent scorecard row into `meta_dq_runs`.
- **How it works and alternatives rejected:** Great Expectations and Soda add large dependency trees, verbose YAML checkpoints, or SaaS cloud portals for rules that Pydantic v2 (`mypy`-checked) and SQL assertions run in milliseconds offline with zero extra packages.
- **Scale-out path:** At enterprise scale with dozens of non-engineering data stewards who need a hosted alerting UI, pair these same SQL assertions with Soda, Elementary, or Monte Carlo connected to Slack/PagerDuty.

### Decision 6: Deterministic offline classifier + pluggable LLM adapter + 4-trigger human review

- **In plain English:** Do not pay an AI API to guess labels for 9,855 contracts on every test run, and never let software rubber-stamp a PHP 100 million public contract without human review.
- **Real example:** On `150` real DPWH projects hand-labeled across 6 structure classes (`25` per class in `eval/labeled_projects.jsonl`), the offline classifier scores **`0.9802` macro F1 (`98.0%` accuracy)** and **`0.1364` ECE**. All `3` errors (`23DB0016`, `23DI0053`, `22PA0187`) fell back safely to `multi_scope_unclear` at `0.68` confidence (`< 0.80`), so all 3 automatically routed to human review rather than silently auto-approving wrong labels.
- **How it works and alternatives rejected (`ADR-0003`):**
  1. Offline deterministic mode (`src/infrapulse/triage.py`) guarantees `$0`, zero-key, repeatable CI gating (`infrapulse eval --check-baseline eval/baseline.json` fails if macro or weighted F1 drops by more than `0.01`).
  2. Optional pluggable adapters support `GEMINI_API_KEY`, `OLLAMA_HOST`, or `ANTHROPIC_API_KEY` behind the same `TriageInput` -> `TriageResult` contract.
  3. **4-trigger Human-in-the-Loop (HITL) safety net:** Any project with confidence `< 0.80`, `PSGC mismatch`, `cost > ABC`, or `contract_cost_php >= PHP 100M` routes to `human_review_queue` (`43` of `150`, or `28.67%` on the balanced eval set). Across all `9,855` production contracts (`eda.json`), `6,265` (`63.57%`) escalate honestly because `5,781` (`PHP 337.69B`) genuinely omit the physical structure in their title, while `3,590` (`36.43%`) auto-approve into concrete categories.
- **Failure mode and scale-out path:** Keyword/pattern scoring can miss novel engineering phrasing (like "Rechanneling" in `22PA0187`). In production, feed resolved `human_review_queue` labels back into the evaluation set, run shadow comparisons against an LLM adapter, and monitor confidence drift over time.

### Decision 7: Static Gold JSON on GitHub Pages + local FastAPI `/api/v1` instead of DuckDB-WASM or free PaaS hosting

- **In plain English:** Pre-package the cleaned Gold summary into tiny JSON files so the public web app loads instantly at `$0` forever with zero server sleep delays, while still keeping a real typed REST API for local and Docker production workflows.
- **Real example:** `web/public/data/` holds `summary.json`, `eda.json`, `projects.json`, `dq.json`, `eval.json`, and `lineage.json` (`~1.2 MB` gzipped total), letting a browser walk through the 6-chapter EDA story and filter all `9,855` contracts instantly with zero backend latency. Meanwhile, `src/infrapulse/api.py` provides 11 typed FastAPI endpoints (`/api/v1/kpis/*`, `/api/v1/projects`, `/api/v1/triage`, `/api/v1/review-queue/{id}`) with RFC 7807 (`application/problem+json`) error contracts and checked-in `docs/openapi.json`.
- **How it works and alternatives rejected:** Free PaaS tiers (Render, Fly, Railway) impose cold-start sleep delays or credit-card caps; DuckDB-WASM downloads a `~30 MB` WebAssembly binary on first paint. Removing the confusing `API toggle` button from the public navbar keeps the civic ledger focused while keeping FastAPI first-class via Docker or local `uvicorn`.
- **Scale-out path:** Once datasets exceed ~50,000 rows (too big for client-side JSON download), switch the frontend's data fetcher to paginated server queries against FastAPI backed by Postgres/ClickHouse/Snowflake and Redis caching.

### Decision 8: Accessible sticky scrollytelling, faceted ARIA comboboxes, live ISO 4217 currency inputs, and Marimo storytelling

- **In plain English:** Open the web app with a guided six-chapter data story so beginners see the evidence before touching filters, make every dropdown show only real options that exist so users never hit zero-result searches, format peso figures cleanly as you type, and keep the interactive Marimo notebook synchronized from the exact same DuckDB receipts (`ADR-0006`).
- **Real example:** `StoryView.tsx` pairs six plain-English chapters (coverage bias, 3 date formats and 366x fan-out, bimodal costs and ABC clustering, schedule delays up to `+1,628` days, national vs local HHI, and rainfall vs full-ledger AI triage) with a sticky Apache ECharts panel synced via `IntersectionObserver` and keyboard jump buttons, plus one-click deep links into pre-filtered `Projects` (`Over ABC`, `24EE0036`, `ABRA`). In `ProjectsView.tsx`, selecting `Region III` immediately narrows `Province`, `Contractor`, `ContractID`, and `Description` comboboxes with live hit counts (`(N)`). In `AiTriageView.tsx`, typing `102000000` formats live as `PHP 102,000,000`. Both `StoryView.tsx` and `notebooks/01_flood_control_story.py` read from `compute_eda_report()` (`src/infrapulse/eda.py` -> `eda.json`), guaranteeing zero numeric drift.
- **How it works and alternatives rejected:** `ADR-0006` rejected GSAP/Lenis smooth-scroll hijacking and splash preloaders because they override native scrolling, add bundle weight, and risk keyboard/reduced-motion accessibility regressions. Streamlit makes WCAG 2.2 AA accessibility, custom Light/Dark semantic tokens (`Warm Stone Paper` and `Archival Warm Slate`), anti-FOUC dark-mode loading, and sub-50ms cross-filtered comboboxes difficult to control. Static React + Apache ECharts + `@axe-core/playwright` E2E verifies 0 WCAG 2.2 AA violations and 0 console errors across desktop and mobile viewports.

## 4. Honest production-readiness scorecard

Senior reviewers look for honesty about what is production-grade today versus what multi-tenant enterprise scale adds:

| Dimension | Production-grade today in InfraPulse PH | What enterprise multi-tenant scale adds |
|---|---|---|
| **Ingestion and provenance** | SHA-256 manifests, license tracking, pre-Bronze schema-drift halt | Streaming CDC or webhook ingestion, schema registry (Confluent / Glue) |
| **Storage and modeling** | Transactional DuckDB Medallion, idempotent upsert, `dbt-duckdb` (6 models, 21 tests), partitioned Parquet | Cloud object store (S3/GCS) + Iceberg/Delta catalog, distributed MPP warehouse |
| **Data quality and observability** | 6-rule DQ gate, quarantine DLQ with raw JSON, `meta_dq_runs` SLA enforcement, column lineage | OpenTelemetry metrics, Prometheus/Grafana alerts, PagerDuty/Slack notifications |
| **Orchestration and CI/CD** | GitHub Actions CI + scheduled refresh, multi-stage Docker build, branch promotion policy gate | Airflow, Dagster, or Temporal with backfill UI, sensors, and retry queues |
| **Security and API** | Typed FastAPI `/api/v1`, RFC 7807 errors, DuckDB R/W lock separation, zero committed secrets | OAuth2 / OIDC RBAC, rate limiting, API gateway WAF, KMS secret rotation |
| **Applied AI governance** | 150-row real stratified eval set, macro F1 regression gate, ECE calibration, 4-trigger HITL queue | Online drift monitoring, shadow deployments, active-learning label loop |
