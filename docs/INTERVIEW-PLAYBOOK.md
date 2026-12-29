# Interview playbook: Explaining and defending InfraPulse PH

Use this playbook to explain InfraPulse PH clearly to non-technical recruiters, hiring managers, and staff-level system-design interviewers without memorizing buzzwords. Every number below comes directly from verified repository outputs.

- **Need the plain-English domain primer first?** Read [docs/START-HERE.md](START-HERE.md).
- **Need the full architectural tradeoffs and rejected options?** Read [docs/WHY-AND-HOW.md](WHY-AND-HOW.md).

## 1. Four spoken scripts (pick by interview length)

### 30-second elevator pitch (recruiter screen)

"I built InfraPulse PH, a free open-source data platform that audits 9,855 real Philippine government flood-control contracts worth PHP 547.60 billion. The raw public spreadsheets had mixed date formats, 60 impossible province-region mismatches, 770 contracts priced above their legal budget ceiling, and 64.5% of projects hidden under one generic work-type label. I built an automated DuckDB and dbt data warehouse that isolates broken math without hiding audit anomalies, an offline-evaluated AI classifier with a 4-trigger human-review safety net at 98% accuracy, a FastAPI backend, and a fast public web ledger hosted for zero dollars."

### 2-minute architecture summary (hiring manager)

"Public infrastructure portals publish raw CSVs that quietly break dashboards. On real Philippine DPWH flood-control data, one single contract (`24EE0036`) mixes three date formats in one row and tags a project in Roxas, Palawan under Isabela province hundreds of kilometers away.

I engineered the solution in five stages on a 100% free open-source stack:

1. **Provenance and contracts:** `fetch.py` records SHA-256 fingerprints for all three public sources (DPWH contracts, PSA official geographic codes, and Open-Meteo daily rainfall), and `contracts.py` halts immediately if an upstream CSV renames a required column.
2. **Medallion warehouse and DQ gate:** `warehouse.py` runs DuckDB Bronze, Silver, and Gold builds transactionally. Blocking math errors go to a raw-JSON quarantine table; real-world audit signals like over-budget contracts (770) or geographic conflicts (60) stay visible in Silver with explicit warning flags.
3. **Analytics engineering (`dbt-duckdb`):** Six SQL models and 21 automated tests build a Star Schema that prevents a 366x join fan-out bug when combining contracts with daily rainfall, and export partitioned Parquet plus compact Gold JSON.
4. **Evaluated applied AI:** Because 64.5% of contracts share one vague label, I labeled 150 real projects across 6 physical structure types, built a deterministic offline baseline hitting 0.9802 macro F1 (with optional Gemini, Ollama, or Claude adapters), and enforced a 4-trigger human-review queue for uncertain, mismatched, over-budget, or PHP 100M+ contracts.
5. **Product serving:** I shipped both a typed FastAPI `/api/v1` service and a dual-theme React and ECharts civic ledger with Playwright E2E tests and a Marimo data-storytelling notebook."

### 10-minute live portfolio walkthrough (screen-share order)

1. **Minute 0 to 2 (The Story):** Open the web app's opening **Story** tab (`StoryView.tsx`) and step through Chapters 1 to 3 (partial-year coverage bias in 2018-2020 and 2025, raw contract `24EE0036` with 3 date formats + Roxas Palawan vs. Isabela mismatch, `366x` Region III join fan-out, and bimodal costs peaking at `25M-50M` and `75M-100M`). Click **Filter Projects to Over ABC** to jump directly from the narrative into the `770` over-ABC rows.
2. **Minute 2 to 4 (Executive Overview & Local HHI):** Switch to `Overview` for `PHP 547.60B` total spend, Region III leading (`17.9%`), national HHI (`28.99`) contrasted with Chapter 5's `4` locally concentrated provinces (`>= 2,500`), and the honest Region XI vs. Region III rainfall scatter plot.
3. **Minute 4 to 6 (Projects & Data Quality):** Filter `Projects` with the deterministic faceted comboboxes (showing zero dead-end searches and inspecting `23FA0034` or `18EB0118`), then switch to `Data Quality` to show SLA thresholds, SHA-256 manifests, and column-level lineage.
4. **Minute 6 to 8 (AI Triage Lab):** Show the 6x6 confusion matrix (`0.9802` macro F1, all 3 eval mistakes safely routed to review; `63.57%` full-ledger escalation across 9,855 contracts) and run a live simulation with a `PHP 102M` over-ABC contract so two human-review triggers fire immediately.
5. **Minute 8 to 10 (Code, Notebook, & Tradeoffs):** Open the synchronized browser-executed 6-chapter Marimo WASM notebook ([https://jpsam07.github.io/infrapulse-ph/notebook/](https://jpsam07.github.io/infrapulse-ph/notebook/), built in `--mode run --show-code` with 9 interactive Apache ECharts charts from `notebooks/01_flood_control_story.py`), open `docs/ARCHITECTURE.md` (Cloud-to-OSS matrix), and run `uv run pytest -v` locally to verify offline reproducibility with zero API keys.

### 45-minute system-design whiteboard blueprint

- **Minutes 0 to 5 (Clarify problem and scale):** State current scale (`9,855` contracts, `11,688` weather rows, `< 50 MB`, `$0` OSS constraint) and ask whether the interviewer wants to focus on current architecture or 100M-row enterprise scale-out.
- **Minutes 5 to 15 (Ingestion, contracts, and failure isolation):** Draw `fetch.py` (SHA-256 manifest) -> `contracts.py` (pre-Bronze `SchemaDriftError`) -> Bronze -> 6-rule DQ Gate splitting blocking errors (`quarantine_projects`) from non-blocking audit flags (`dq_findings` + Silver) -> `meta_dq_runs` SLA gate.
- **Minutes 15 to 25 (Dimensional modeling and idempotency):** Draw `fact_flood_projects` + `fact_weather_daily` + dimensions (`dim_location_psgc`, `dim_contractor`, `dim_date`). Cite the 366x Region III fan-out proof (`PHP 35.25B` -> `PHP 12.90T`) and idempotent crash recovery keyed by `batch_id` + `global_id`.
- **Minutes 25 to 35 (Evaluated AI and human-in-the-loop):** Explain the 64.5% generic label skew, the 150-row balanced real eval set (`25` per class), why deterministic offline evaluation runs in CI (`0.9802` macro F1 regression gate), ECE calibration (`0.1364`, safely under-confident), and the 4-trigger review policy (`28.67%` escalation).
- **Minutes 35 to 45 (Serving, security, and 100M-row evolution):** Contrast static Gold JSON (`~1.2 MB` gzipped) vs. FastAPI `/api/v1` (RFC 7807 errors, DuckDB R/W lock separation), then map every layer 1-to-1 to enterprise cloud (S3/Iceberg, Snowflake/BigQuery, Dagster/Airflow, OAuth2/WAF, active learning).

## 2. Explain it two ways: Recruiter vs. Staff Engineer

| Topic | How to explain to a non-technical recruiter | How to explain to a staff engineer |
|---|---|---|
| **ABC (Approved Budget)** | "It is the government's legal maximum price cap for a project. Finding 770 contracts priced above that cap is an audit flag worth checking." | "RA 9184 Section 31 / RA 12009 sets ABC as an absolute bid ceiling. We flag `contract_cost_php > abc_php` as a non-blocking `WARN` hygiene signal and SLA metric (`warn > 10%`), never silently dropping it." |
| **PSGC mismatch** | "One project in Palawan was accidentally typed under Isabela province hundreds of kilometers away. We check every row against the national address standard." | "We normalize province strings against PSA PSGC `dim_location_psgc` and flag `region_key != psgc_expected_region_key` (`60` rows, `0.61%`), preserving reported vs. expected keys for auditability." |
| **Medallion architecture** | "Three clean stages: raw original receipts, cleaned and fact-checked rows, and final summary charts." | "Immutable batch-tagged Bronze landing, transactional idempotent Silver upserts keyed by `global_id`, and Gold star-schema marts built with `dbt-duckdb` (`6` models, `21` tests)." |
| **Quarantine vs. hygiene** | "If a row has broken math like negative cost, we block it so totals stay accurate. If it has a real-world red flag like going over budget, we keep it and mark it clearly." | "Blocking `ERROR` rules isolate rows with verbatim `raw_payload` JSON into `quarantine_projects` before Silver; `WARN`/`INFO` anomalies promote with boolean flags and rows in `dq_findings`." |
| **Star schema & fan-out** | "Putting contracts and daily weather in one giant spreadsheet accidentally counts every contract 366 times in a leap year, turning PHP 35B into PHP 12.9 trillion." | "Keeping `fact_flood_projects` (`global_id` grain) separate from `fact_weather_daily` (`region_key + weather_date` grain) avoids multiplicative fan-out; rainfall aggregates to region-year before joining." |
| **HHI (`28.99`)** | "A standard market-share score from 0 to 10,000. At 28.99, no single contractor owns the national budget (the biggest firm holds 1.51%)." | "Window-computed sum of squared contractor spend shares in `v_kpi_contractor_concentration`. National HHI of `28.99` is well below the `1,500` threshold, though local district concentration remains inspectable via filters." |
| **Macro F1 (`0.9802`)** | "Out of 150 real projects checked by hand across 6 building types, the classifier got 98% right across both common and rare types." | "Unweighted mean of per-class F1 across `25` stratified real rows per class (`eval/labeled_projects.jsonl`), enforced in CI with a `0.01` regression threshold against `eval/baseline.json`." |
| **ECE (`0.1364`)** | "Measures whether the classifier's confidence percentage matches reality. Ours is slightly cautious, which is safer because edge cases ask a human." | "5-bin Expected Calibration Error of `0.1364`: the `0.8-0.9` bin averages `0.8757` confidence at `1.0` empirical accuracy (under-confident rather than over-confident), routing all 3 errors to HITL." |
| **4-trigger HITL** | "Software never rubber-stamps risky contracts. Anything uncertain, mismatched, over budget, or worth PHP 100M+ automatically goes to a human reviewer." | "`evaluate_escalation()` enforces OR-composed gates (`confidence < 0.80`, `has_psgc_region_mismatch`, `cost_exceeds_abc`, `contract_cost_php >= 100M`), persisting items in DuckDB `human_review_queue` with `PATCH` audit resolutions." |
| **Static Gold JSON** | "We pre-build compact summary files so the public website loads in under a second for free with no server lag." | "Exporting `~1.2 MB` gzipped JSON bundles decouples public GitHub Pages reads from DuckDB's single-writer lock while keeping FastAPI `/api/v1` (RFC 7807 + OpenAPI 3.1) for local and Docker services." |

## 3. Sixteen tough interview questions and honest answers

### Data engineering and reliability

1. **"What happens if the pipeline crashes halfway through loading Silver?"**
   `meta_pipeline_runs` logs `FAILED`, Silver stays rolled back at its last consistent commit, and re-running `infrapulse build --batch-id <id>` removes only that batch in Bronze and upserts Silver by `global_id`, producing zero duplicates (`test_failure_and_idempotent_rerun_produces_zero_duplicates`).
2. **"How do you stop an upstream CSV column rename from silently producing NULLs?"**
   `contracts.py` checks `REQUIRED_BETTERGOV_COLUMNS` before Bronze loads and raises `SchemaDriftError` immediately, halting the run before corrupted data reaches DuckDB (`test_schema_drift_raises_before_bronze_load`).
3. **"Why use BOTH Python `warehouse.py` and `dbt-duckdb`? Isn't that redundant?"**
   They own distinct boundaries: Python handles pre-Bronze SHA-256 verification, schema-drift fail-fast, raw-JSON quarantine capture, and crash recovery. `dbt-duckdb` owns modular Silver-to-Gold SQL, declarative schema tests, singular business assertions (21 tests), and SQL lineage.
4. **"DuckDB is a single-writer database. What happens when two FastAPI users hit `POST /api/v1/triage` at the same time?"**
   Read endpoints open short-lived `read_only=True` connections, while write endpoints (`POST /api/v1/triage`, `PATCH /api/v1/review-queue/{id}`) acquire an explicit serialized write lock around short transactions (`ADR-0004`). For multi-node concurrent writes at scale, swap the review-queue store to PostgreSQL.
5. **"How would you scale this architecture from 9,855 rows to 100 million rows?"**
   Keep the exact Medallion boundaries, `dbt/` SQL models, and Parquet contracts. Replace local files with S3/GCS + Apache Iceberg, DuckDB with Snowflake/BigQuery/ClickHouse, GitHub Actions cron with Dagster or Airflow incremental watermarks, and static client JSON with API-backed pagination and Redis caching.

### Data quality and domain honesty

6. **"Are you claiming the 770 over-ABC contracts are proof of corruption?"**
   No. `PRODUCT.md` and every Story chapter's `What this data cannot prove` callout state explicitly that these are objective public-finance audit signals, not legal conclusions. Our Phase 8 EDA further splits those `770` rows: `509` are tiny centavo/rounding overages (`0.00%` rounded), `145` sit within `+1%`, and `116` exceed ABC by more than `+1%` (`PHP 6.07B`, topped by `22JA0038` at `+7.72%` and `23I00087` at `+3.26%`). Similarly, deep negative variances like `-97.52%` on `23FA0034` reflect `109` multi-component ContractIDs repeating one parent ABC across sub-rows, not 97% discounts.
7. **"Why didn't you drop the 60 PSGC-mismatch rows or auto-overwrite Isabela to Palawan?"**
   Dropping them hides real spending; silently overwriting raw fields destroys audit provenance. Instead, we preserve `region_reported` and `province_reported`, attach `psgc_expected_region_key` and `has_psgc_region_mismatch = true`, and let human auditors see the exact conflict (`24EE0036`).
8. **"Region XI gets the most rain (`3,666 mm/yr`) but gets nearly 5x less money than Region III (`2,282 mm/yr`). Does that mean budgets are misallocated?"**
   Not automatically. Rainfall is only one input to flood risk; flat, densely populated alluvial basins like Pampanga and Bulacan in Region III collect huge upstream runoff even with less local rainfall. Showing rainfall alongside spending surfaces a concrete policy question rather than making an unsupported causal claim.
9. **"Your national HHI is `28.99`, which looks very competitive. Could contractor concentration still exist locally?"**
   Yes, and our Phase 8 EDA proves it quantitatively. Across provinces with at least 20 contracts, **4 markets cross the `2,500` highly concentrated threshold**: Muntinlupa City (`3,055.6`), Apayao (`2,834.0`), Ifugao (`2,570.1`), and Las Piñas City (`2,530.8`), where one firm holds `46%` to `53%` of local spend. Larger provinces like Abra (`2,399.6` across 105 projects and 12 firms) and Bukidnon (`1,939.2`) are moderately concentrated, and joint ventures win contracts 60% larger at the median (`PHP 77.16M` vs `PHP 48.25M` for solo firms). High local HHI in remote provinces can still reflect a thin local contractor pool rather than collusion.

### Applied AI and evaluation

10. **"Isn't a deterministic rule/pattern baseline 'cheating' compared to calling an LLM?"**
    No. Engineering starts with a fast, measurable, zero-cost baseline before paying for LLM latency and token cost. Our deterministic baseline hits `0.9802` macro F1 offline on 150 real projects, keeps CI 100% reproducible with zero API keys, and sits behind the exact same typed interface as our optional Gemini, Ollama, and Anthropic adapters.
11. **"What did your classifier get wrong on the 150-row evaluation set?"**
    Exactly 3 rows (`23DB0016` and `23DI0053` mentioning "Riverbank Protection", and `22PA0187` mentioning "Rechanneling"). Every single one fell back conservatively to `multi_scope_unclear` at `0.68` confidence (`< 0.80`), so all 3 automatically escalated to human review instead of silently shipping wrong labels.
12. **"Why is your ECE `0.1364` when accuracy is `98%`?"**
    Because the classifier is intentionally under-confident: in the `0.8-0.9` confidence bucket (`111` rows), average confidence is `0.8757` while empirical accuracy is `1.00`. Under-confidence creates a slightly higher ECE number but fails safely by pushing borderline contracts to human review rather than over-confidently auto-approving errors.
13. **"Why escalate `28.67%` on the eval set, and what happens on all `9,855` contracts?"**
    We report both numbers honestly. On the balanced 150-row eval set, `28.67%` escalate. Across the full 9,855-row ledger (`eda.json`), `6,265` (`63.57%`) escalate because `5,781` contracts (`PHP 337.69B`) genuinely omit any physical structure in their public title, alongside `770` over-ABC, `599` high-value (`>= PHP 100M`), and `60` PSGC mismatch triggers. Auto-approving `3,590` clear titles while routing vague or high-risk contracts to human reviewers with Bills of Quantities is far safer than letting software guess on billion-peso public works.

### Frontend, testing, and AI-assisted workflow

14. **"Why React + ECharts + static JSON instead of Streamlit or Power BI?"**
    Power BI requires paid licensing for public sharing and Streamlit makes WCAG 2.2 AA accessibility, custom Light/Dark semantic tokens, anti-FOUC theme loading, and sub-50ms cross-filtered ARIA comboboxes harder to enforce. Static React + ECharts runs free on GitHub Pages with deterministic Playwright desktop/mobile E2E tests.
15. **"How do you prevent XSS, SQL injection, or broken builds?"**
    FastAPI uses parameterized DuckDB queries, Pydantic v2 validation, and RFC 7807 errors. React escapes all rendered text via JSX. CI runs `ruff`, `mypy`, `pytest`, `dbt build`, `infrapulse eval --check-baseline`, Playwright E2E, `tool/check_docs.sh`, and `tool/check_promotion_policy.sh` on every change.
16. **"How much of this project was AI-generated, and what did you personally own?"**
    Be direct and honest: I led the product framing, `$0` OSS constraint, all seven ADRs (`0001` to `0007`), domain alignment, statistical rigor rules, UX critiques (removing clutter, enforcing accessible comboboxes, adding sticky scrollytelling and beginner explainers), branch promotion gates, and verification. AI accelerated boilerplate drafting across SQL, Python, React, and docs, while every claim, WCAG audit, and test was verified mechanically offline.

## 4. Fifteen-minute pre-interview refresh checklist

1. Skim the 2-minute summary and the 10-row Recruiter-vs-Staff table above (5 minutes).
2. Open the **Story** tab (or the [live Marimo WASM notebook](https://jpsam07.github.io/infrapulse-ph/notebook/) from [notebooks/01_flood_control_story.py](../notebooks/01_flood_control_story.py)) and recall five real contract IDs (`24EE0036` Roxas Palawan vs. Isabela + 3 date formats, `23I00087` PHP 110.97M + `+3.26%` over ABC, `22JA0038` `+7.72%` max over-ABC, `23FA0034` 3-row multi-component package, `18EB0118` `+1,628` days late) plus the `366x` Region III fan-out proof (`PHP 35.25B` -> `PHP 12.90T`) (5 minutes).
3. Run `uv run pytest -v && bash tool/check_docs.sh` locally so you know the repo is green if asked to share your terminal (5 minutes).
