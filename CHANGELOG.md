# Changelog

All notable changes to InfraPulse PH are documented here. Entries are grouped by user impact following Keep a Changelog and Semantic Versioning.

## [Unreleased]

### Security
- **Docker Compose passwords:** The published default PostgreSQL password and Superset secret key are gone. `make lakehouse-up` writes random ones to `.env`, and Compose refuses to start without them. Existing stacks need the password change in the runbook.
- **Unowned links:** API errors and lineage events no longer point to a domain and a GitHub account that nobody has registered. API errors now use the type `about:blank`.
- **Notebook charts:** The browser checks the ECharts file from the CDN against a fixed hash.

### Changed
- **Opening headline:** The Story view opens with a finding, the share of spending in projects costing PHP 75M to 100M, in place of a generic title.
- **Removed projects:** A project that leaves the source file, or becomes invalid, now leaves Silver and Gold too. Its earlier versions stay in project history.
- **Dagster quality gate:** Dagster builds now stop when more than 5% of rows are quarantined, as `--enforce-sla` does.
- **Dependencies:** Python 3.15 in the Docker images, FastAPI 0.170, Vite 8, TypeScript 7, MLflow 3, Superset 6, and newer Marquez and Prometheus.
- **CI:** Runs the whole pipeline in the Tier 2 containers and checks that it used each service (`tool/check_stack.sh`). CI also runs the tests on the Python version the images ship. The check uses throwaway volumes and host ports, so it can run beside a real stack.
- **Dagster memory limit:** 2 GB, up from 768 MB. A full build peaks at about 1.4 GB.
- **PostgreSQL schema:** Alembic creates and upgrades it when the API container starts. Existing reviews are kept.

### Removed
- **SeaweedFS, OpenTofu, and OPA:** Nothing used them (ADR-0019). The API key still protects reviews and costly endpoints.

### Added
- **Unfinished contracts:** A new view shows flood-control contracts that are not completed, from a second public source and apart from the ledger. On 2025-10-27, 4,090 of 6,723 ongoing contracts were past their original due date. Extensions are not in the source, so the site does not call them late (ADR-0020).
- **Safer weekly refresh:** It compares the sources with the live site first. If nothing changed, it reuses the last site. If a source changed too much, it stops until a person accepts that exact file.
- **Refresh issue:** A failed refresh opens one GitHub issue, and the next good run closes it.
- **Optional Dagster schedule:** Set `INFRAPULSE_REFRESH_SCHEDULE=on` in `.env` to check the live sources every Monday in the self-hosted stack. It is off by default.
- **Data dates:** Every page shows when the source was last edited, checked, and published, and warns when checks have stopped for more than 14 days.
- **Container pipeline:** `medallion_pipeline_job` in Dagster runs every step, including exports and a feature snapshot.
- **Superset connection:** `InfraPulse Gold` reads the exported Parquet files.
- **Warnings:** The log says when Marquez or MLflow is configured but cannot be reached.
- **Backups:** `make backup-volumes` archives the Tier 2 Docker volumes before an image upgrade. The runbook has the restore steps.

### Fixed
- **Link previews:** The share image now has a full web address. Sites that show previews may not load a relative one.
- **Provinces with equal concentration:** They were exported in a random order, so the same data could give different files.
- **Typed-in totals:** The site and notebook now read every source total from the published data. Before, a changed source left old numbers on the page and failed the browser tests.
- **Region IV-B mismatches:** The story said 33. The data has 32.
- **Exports after a failed build:** `infrapulse export-bi` now refuses to publish the details of source files that the last build did not put in Gold.
- **Failed quality gate:** With `--enforce-sla`, a build that failed its gate still replaced Silver and Gold. It now leaves both unchanged, and exports describe the last published batch.
- **Reruns:** Building the same download twice doubled the rows in Bronze, findings, and project history. The second build now replaces the first.
- **Dagster:** It never loaded its assets, and the image lacked the data contract. Both are fixed.
- **Linux:** Containers run as the host user, so they can write to `data/`.
- **MLflow:** Runs one worker without background jobs, since version 3 ran out of memory. Existing databases are upgraded on start.
- **Superset:** Sets up its database on start. The login page returned HTTP 500 while the health check passed.
- **Marquez:** Uses its own database and the configured login. It could never connect before.

## [2.2.0] - 2027-01-01

### Security
- **API key (`ADR-0018`):** Reviews, quarantine, LLM triage, and live retraining need an `X-API-Key` header once `INFRAPULSE_API_KEY` is set. The Docker image always requires it.
- **Leaks:** Server errors no longer return exception text, and the Gemini key is sent in a header. A failed Gemini call could return that key to the caller.
- **Docker Compose:** Ports bind to `127.0.0.1` only.
- **Scanning:** CodeQL, dependency audits, and Dependabot updates.

### Fixed
- **Completion window (`ADR-0017`):** The site and docs now say that the source lists only projects completed from July 2022 to May 2025, and show the late rate without the 135 projects due before then (`8.07%` instead of `9.25%`).
- **Project and contract counts (`ADR-0017`):** Rows are called projects (`9,855`), separate from distinct contracts (`9,698`).
- **Regional map:** Official region boundaries replace hand-drawn shapes. BARMM appears in gray because the source files no projects under it.
- **Data date:** The site shows when the source was last edited instead of the export date.
- **Docker:** The API image includes the PostgreSQL driver, and Dagster gets its own dependencies. Both failed before.
- **OPA policy:** Errors in the `masked_columns` rules stopped the policy from loading.
- **Metrics:** Requests are labeled by route, and failed requests are counted.
- **Findings:** Removed the retired `55.66%` late claim from the summary.
- **Lateness (`ADR-0016`):** A schedule variance of 0 or +1 day now counts as on time, and headlines count delays over 30 days.
- **Audit flags:** The tile counts only overages above 1% of budget, plus region mismatches.
- **Setup and deploy:** `make verify` no longer requires the `openspec` CLI, and browser tests gate each deploy.

### Added
- CI builds and starts the containers, tests the OPA policies, and validates OpenTofu. Release pull requests run the browser tests before merge.
- `SECURITY.md`, and release and rollback steps in the runbook.

## [2.1.0] - 2026-12-31

### Fixed
- **CI:** Pinned scikit-learn below 1.10 so every Python version runs the same release, and replaced a parameter that only 1.10 accepts.
- **Live site:** The Pages workflow now publishes every exported data file and fails if one the app needs is missing. `ml_risk.json`, `stats.json`, and `search_eval.json` were returning 404.
- **Delay model (`ADR-0015`):** The threshold is chosen on 2023 instead of the 2024 test year. Contractor history and training labels use only outcomes settled at that point in time. PR-AUC is now `0.2083` (95% interval `0.1304` to `0.3158`) vs `0.0907` baseline, replacing `0.2429` vs `0.0721`.
- **Classifier claims:** The `0.9802` F1 is now described as agreement with rule-derived labels, not accuracy.
- **Data Quality view:** Rule counts cover the latest batch only. They were summed over every stored batch, which doubled them.
- **Data-quality gate:** Docs and diagrams now say seven rules, matching the code.

### Added
- MIT `LICENSE`.
- `infrapulse blind-sample` and `infrapulse score-blind`, plus a 150-contract blind sample labeled by an AI model. The rules score `89.3%` accuracy (95% interval `83.4%` to `93.3%`); a person has not checked the labels.
- Bootstrap intervals and peso-value sensitivity in `ml_risk.json`.
- `GET /api/v1/search` (BM25).

### Changed
- Every link to the notebook uses the same label and opens the same page.
- The package, API, and web app all report version `2.0.0`.
- Upgraded to ECharts `6.1.0`, which fixes a cross-site scripting advisory, and split the web bundle.
- Search defaults to BM25 in the CLI and web app. Hybrid search is now opt-in.

## [2.0.0] - 2026-12-31

### Added
- **Governed `dbt` semantic serving and Reverse ETL (`ADR-0013`):** Added `dbt/models/marts/obt_flood_control_serving.sql`, `gold_verified_work_type_overrides.sql`, `assert_obt_matches_fact_centavos.sql` (`61/61` dbt checks passing), `src/infrapulse/semantic.py`, `infrapulse sync-feedback`, Delta `compact_and_vacuum()`, standardized four lifecycle timestamps, and wired `--use-dlt` ingestion.
- **Inferential statistics and leakage-free Classical Tabular ML (`ADR-0014`):** Added `src/infrapulse/stats.py` (mix-rate decomposition residual `5.33e-15`, bootstrap 95% CIs, Benjamini-Hochberg FDR permutation tests) and `src/infrapulse/ml_risk.py` (chronological `<= 2023 -> 2024` Severe Delay Risk: PR-AUC `0.0721 -> 0.2429`, ROC-AUC `0.8564`, `tau* = 0.11`, additive per-contract drivers, PSI/KS drift, MLflow logging).
- **Honest 3-tier classification ladder and full-corpus Hybrid Search:** Separated Tier 0 Heuristic Rules (`0.9802` macro F1), Tier 1 Offline Supervised NLP (`0.8825` 5-fold OOF / `0.8706` 70/30 holdout macro F1), and Tier 2 Pluggable LLM Adapter with prompt-injection guard; upgraded `search.py` evaluation to the full `9,698`-contract corpus comparing BM25, Dense SVD-64, and Hybrid RRF.
- **Geospatial storytelling and `ML & AI Lab` UI:** Added normalized `Leaflet` (`BSD-2-Clause`) Philippine regional choropleth (`web/src/components/PhilippinesRegionalMap.tsx` + `web/public/geo/ph_regions.geojson`) with interval toggle and paired sorted bar chart, Tell-Show-Why chart titles, direct scatter outlier labels, and 3-panel `ML & AI Lab`.
- **Diataxis documentation suite:** Published `docs/GETTING-STARTED.md`, `docs/DESIGN-TRADEOFFS.md`, `docs/METHODOLOGY.md`, and `docs/FINDINGS.md`, merged Cloud Equivalence & Operating Cost into `docs/ARCHITECTURE.md`, and merged Brand & Logo specs into `DESIGN.md`.

### Changed
- **Right-sized Tier 2 Docker Compose:** Added `Apache Superset` to `--profile lakehouse`, wired `--profile observability` (`Marquez`, `OPA`, `Prometheus`), and removed unwired container theater.
- **Refreshed visual assets:** Regenerated custom Light/Dark SVGs, interactive Archify HTML explorers, and Light/Dark Playwright desktop screenshots.

### Removed
- Removed personal job-search and redundant public docs (`LOOM-WALKTHROUGH.md`, `INTERVIEW-PLAYBOOK.md`, `PORTFOLIO-CASE-STUDY.md`, `ROSETTA-STONE-FINOPS.md`, `EXECUTIVE-BRIEF.md`, `BRAND.md`, `EDA-STORY-CONTEXT.md`, `EDA-STORY-BLUEPRINT.md`).

## [1.5.0] - 2026-12-29

### Added
- **9 interactive Apache ECharts visuals in the Marimo WASM notebook:** Replaced all 9 static SVG charts in `notebooks/01_flood_control_story.py` with a reusable pure-Python `render_echarts_card()` helper using `mo.iframe` and Apache ECharts `5.6.0` (hover tooltips with exact values, responsive `ResizeObserver` sizing, `tooltip.confine`, and Save-as-PNG toolbox across all 6 chapters, with zero extra Python dependencies).

### Changed
- **Default Marimo WASM export switched to `--mode run --show-code` (`ADR-0007` amendment):** Updated `src/infrapulse/notebook_export.py` (`DEFAULT_EXPORT_MODE = "run"`, `DEFAULT_SHOW_CODE = True`) and moved the embedded-JSON bootstrap cell to the bottom of `notebooks/01_flood_control_story.py`, so opening `/notebook/` renders every chapter, interactive chart, live widget, and readable Python code block immediately with zero editor clutter.
- **Expanded regression tests:** Updated `tests/test_notebook_wasm_export.py` (`18 passed`) and `web/e2e/app.spec.ts` (`8 passed`) to verify `--mode run --show-code`, all 9 mounted ECharts `<canvas>` iframes, two live Pyodide widgets, and the legacy redirect.

## [1.4.1] - 2026-12-29

### Changed
- **Live Marimo WASM edit mode with autorun (`ADR-0007` amendment):** Switched `uv run infrapulse export-notebook` to `--mode edit --no-sandbox` and added `enable_wasm_edit_autorun()` so the generated `index.html` sets `auto_instantiate: true`. Visitors now open the unmistakable live Marimo notebook editor with every chapter, SVG chart, and widget auto-rendered on load.
- **Single-source web link config and clickable live docs:** Centralized all four in-app notebook links in `web/src/config/links.ts` (`NOTEBOOK_URL` defaulting to `./notebook/`, overridable via `VITE_NOTEBOOK_URL`) and added direct clickable links to `https://jpsam07.github.io/infrapulse-ph/` and `https://jpsam07.github.io/infrapulse-ph/notebook/` across `README.md` and `docs/`.

### Fixed
- **Legacy bookmark and cached-tab 404 redirect:** Added a compact redirect page at `web/public/notebooks/flood-control-story.html` forwarding cached pre-v1.4.0 tabs and bookmarks cleanly to `../notebook/`.
- **Local `npm run dev` routing for `/notebook/`:** Added Vite dev-server middleware in `web/vite.config.ts` so opening `/notebook` or `/notebook/` during local development serves `web/public/notebook/index.html` instead of falling back to the React app.
- **Expanded regression tests:** Added unit tests for `--mode edit` and `auto_instantiate` in `tests/test_notebook_wasm_export.py` (`18 passed`) and Playwright E2E coverage for the legacy redirect, edit-mode controls, and two live Pyodide widgets (`8 passed`).

## [1.4.0] - 2026-12-29

### Added
- **Interactive browser-executed Marimo `html-wasm` notebook (`ADR-0007`):** Refactored `notebooks/01_flood_control_story.py` to pure Python stdlib plus `marimo` (zero `duckdb` imports) reading verified Gold JSON receipts (`eda.json`, `summary.json` with compact `top_contracts_by_region`, `eval.json`), keeping all 6 chapters, 9 SVG charts, 5-contract tracer, region picker, and live 4-trigger AI triage simulator identical across local `marimo run` and browser Pyodide.
- **Automated WASM notebook exporter and CI/Pages workflow:** Added `src/infrapulse/notebook_export.py` (`uv run infrapulse export-notebook`), `[dependency-groups].notebook` in `pyproject.toml`, offline staging and triage-parity tests (`tests/test_notebook_wasm_export.py`), `marimo check` in `.github/workflows/ci.yml`, and automated `/notebook/` builds on every push to `main` and Monday refresh in `.github/workflows/deploy-pages.yml`.
- **Live `/notebook/` Playwright E2E verification:** Updated all in-app links (`App.tsx`, `StartHereBanner.tsx`, `StoryView.tsx`) from the retired static HTML dump to `./notebook/` and expanded `web/e2e/app.spec.ts` to verify HTTP 200, zero 404 assets, zero page errors, and live Pyodide widget reactivity on desktop and mobile while maintaining `0` WCAG 2.2 AA violations.

### Removed
- Removed the tracked static `web/public/notebooks/flood-control-story.html` export; generated WASM assets now build cleanly into gitignored `web/public/notebook/`.

## [1.3.0] - 2026-12-29

### Added
- **Comprehensive statistical EDA module (`src/infrapulse/eda.py` -> `eda.json`):** Added typed Pydantic v2 statistical receipts wired into `infrapulse export-bi` and offline tests (`tests/test_phase8_eda.py`) covering 21-column missingness, 3-format date mixing, bimodal cost distributions (median/IQR/MAD/5% trimmed mean), strict vs rounding over-ABC separation, 109 multi-component contracts, schedule delays up to `+1,628` days, coverage bias flags (`2018-2020`, `2025`), Philippines coordinate sanity, Joint Venture vs Solo sizing, local provincial HHI (`>= 2,500`), and full-ledger AI triage (`63.57%` escalated).
- **Accessible sticky scrollytelling `Story` tab (`web/src/views/StoryView.tsx`, `ADR-0006`):** Added a 6-chapter opening `Story` tab synced via `IntersectionObserver`, keyboard chapter jumps, and Apache ECharts sub-views with one-click deep links into pre-filtered `Projects`, `Overview`, `Data Quality`, and `AI Triage Lab`, plus inline `TermExplainer` disclosures and `What this data cannot prove` boundaries. Verified `0` WCAG 2.2 AA violations across all five views on desktop and mobile via `@axe-core/playwright` and `prefers-reduced-motion: reduce`.
- **Upgraded 6-chapter Marimo notebook and walkthrough brief:** Rebuilt `notebooks/01_flood_control_story.py` (`9` accessible SVG charts + 5-contract tracer + region picker + live triage simulator) and regenerated `web/public/notebooks/flood-control-story.html`; added `docs/EDA-STORY-CONTEXT.md`, `docs/EDA-STORY-BLUEPRINT.md`, `docs/adr/0006-phased-eda-storytelling-and-accessible-scrollytelling.md`, and a compact 5-beat portfolio walkthrough script in `docs/PORTFOLIO-CASE-STUDY.md`.

## [1.2.0] - 2026-12-28

### Added
- **Reactive Marimo EDA storytelling notebook (`notebooks/01_flood_control_story.py`):** Added an interactive Python/DuckDB data story tracing raw CSV defects (`24EE0036` multi-format dates and Roxas Palawan vs Isabela conflict, `23I00087` over-ABC escalation) and proving the 366x Region III leap-year join fan-out, plus a static zero-setup HTML export at `web/public/notebooks/flood-control-story.html`.
- **Beginner-first clarity and interview defense docs:** Added `docs/START-HERE.md` (5-minute plain-English domain primer) and `docs/INTERVIEW-PLAYBOOK.md`, upgraded `docs/WHY-AND-HOW.md` into a 4-rung explanation ladder, and expanded `GLOSSARY.md` with plain-English domain and engineering definitions.
- **Plain-English progressive-disclosure web UX:** Added a collapsible 60-second `StartHereBanner` (linking directly to the static Marimo EDA story), keyboard-accessible `44x44 px` `?` `TermExplainer` disclosure buttons on all KPI cards across `Overview`, `Data Quality`, and `AI Triage Lab`, insight-first chart subtitles, footer links to the EDA story and dataflow diagram, and expanded Playwright desktop/mobile E2E assertions.
- **End-of-session knowledge base maintenance:** Encoded mandatory end-of-session `.knowledge/` and `conductor/` maintenance in `AGENTS.md` and backfilled verified Phases 2 through 7 raw snapshots and wiki articles under `.knowledge/`.

## [1.1.0] - 2026-12-28

### Added
- **Brand identity and dual-theme WCAG 2.2 AA design system:** Added `docs/BRAND.md`, custom SVG marks and OG cards, and Warm Stone Paper (Light) / Archival Warm Slate (Dark) editorial themes with anti-FOUC persistence.
- **Web UX hardening and custom diagrams:** Replaced Mermaid blocks with brand-matched Light/Dark SVGs (`docs/assets/diagrams/`) and interactive browser explorers (`web/public/diagrams/`), fixed ECharts axis clipping, added deterministic cross-filtered ARIA comboboxes in `Projects`, and added live ISO 4217 PHP currency inputs in `AI Triage Lab`.
- **System-design defense and case study:** Added `docs/WHY-AND-HOW.md` and `docs/PORTFOLIO-CASE-STUDY.md` and refreshed `README.md`.

## [1.0.0] - 2026-12-28

### Added
- **Repository harness and Karpathy LLM Wiki:** Added tool-agnostic `AGENTS.md`, thin tool shims (`CLAUDE.md`, `.github/copilot-instructions.md`), `PRODUCT.md`, `CAPABILITY-MAP.md`, `GLOSSARY.md`, `DESIGN.md`, `.knowledge/` grounded wiki, and automated `tool/check_docs.sh` and `tool/check_promotion_policy.sh` gates.
- **Architecture decisions (`docs/adr/0001` to `0005`):** Locked `dbt-duckdb` + GitHub Actions orchestration, Pydantic v2 contracts + partitioned Parquet + DQ SLA gates, 6-class flood-control taxonomy + 4-trigger HITL escalation, FastAPI `/api/v1` + RFC 7807 errors, and static React + ECharts GitHub Pages deployment.
- **Data platform hardening:** Added Pydantic v2 manifest/schema-drift contracts, `meta_pipeline_runs`, `meta_dq_runs`, `quarantine_projects` view, contractor `national_hhi`, column-level `lineage_manifest.json`, `infrapulse export-bi`, and a `dbt-duckdb` project (`6` models, `21` schema and singular tests).
- **Evaluated applied AI and FastAPI `/api/v1`:** Added a stratified 150-row real-project evaluation set (`eval/labeled_projects.jsonl`), zero-key deterministic classifier (`0.9802` macro F1 baseline) + optional Gemini/Ollama/Anthropic adapter, DuckDB-backed `human_review_queue`, versioned FastAPI service with RFC 7807 problem details, and checked-in `docs/openapi.json`.
- **Interactive civic-ledger portfolio app and ops:** Built a static React + TypeScript + Tailwind + Apache ECharts web app (`Overview`, `Projects`, `Data Quality`, `AI Triage Lab`) verified with Playwright desktop and mobile E2E tests, multi-stage `Dockerfile`, `docker-compose.yml`, enterprise docs (`docs/BRD-FRD.md`, `docs/RUNBOOK.md`), and GitHub Actions CI/CD + GitHub Pages deployment workflows.

## [0.1.0] - 2026-12-28

### Added
- **Milestone 1 warehouse baseline:** Live public dataset fetcher with SHA-256 `manifest.json` (`9,855` BetterGov DPWH projects, `17` PSA PSGC regions, `81` provinces, `11,688` Open-Meteo rainfall rows), DuckDB Bronze/Silver/Gold star schema, 7-rule Data Quality Gate with quarantine isolation, and idempotent crash-recovery tests.
