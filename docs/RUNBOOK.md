# Operations runbook: InfraPulse PH

This runbook documents standard operating procedures and incident recovery steps for local operators and CI workflows.

## Standard pipeline refresh

Run from the repository root:

```bash
uv run infrapulse fetch
make full-refresh
uv run infrapulse eval --check-baseline eval/baseline.json
uv run infrapulse eval-ml --check-baseline eval/ml_baseline.json
uv run infrapulse eval-search --check-baseline eval/search_baseline.json
```

`make full-refresh` runs `infrapulse build --enforce-sla`, `infrapulse sync-feedback` (Reverse ETL from `human_review_queue` to Gold overrides), `dbt build` (`61/61` checks), and `infrapulse export-bi --require-dbt`.

Sync the browser-executed Marimo WASM notebook (`--mode run --show-code`) when developing (`npm run dev`) or previewing (`npm run preview`) locally:

```bash
uv run infrapulse export-notebook
cd web && npm run build && npm run preview
```

Both `npm run dev` (via Vite dev middleware in `web/vite.config.ts`) and `npm run preview` serve `/notebook/` cleanly once `uv run infrapulse export-notebook` has built `web/public/notebook/index.html`. GitHub Pages publishes the same build as the [interactive Marimo notebook](https://jpsam07.github.io/infrapulse-ph/notebook/).

## Starting the FastAPI service

Local development:

```bash
uv run uvicorn infrapulse.api:app --host 127.0.0.1 --port 8000
```

Docker Compose profiles:

```bash
make lakehouse-up       # SeaweedFS, Postgres 17 + pgvector, Dagster, MLflow OSS, Apache Superset, FastAPI
make observability-up   # Adds Marquez (OpenLineage), OPA, and Prometheus
curl -f http://127.0.0.1:8000/health
curl -f http://127.0.0.1:8000/ready
```

## Incident response playbooks

### 1. Mid-pipeline crash after Bronze landing

- **Symptom:** `meta_pipeline_runs` contains a row with `status = 'FAILED'`, while `silver_flood_projects` remains untouched at the prior consistent state.
- **Recovery:** Re-run `uv run infrapulse build --batch-id <failed-batch-id>`. Because Bronze deletes by `batch_id` and Silver upserts inside a single DuckDB transaction keyed by `global_id`, the rerun is 100% idempotent with zero duplicate rows.

### 2. Upstream CSV schema drift (`SchemaDriftError`)

- **Symptom:** `infrapulse build` exits before Bronze ingestion citing missing required columns in `bettergov_flood_control.csv`.
- **Recovery:** Inspect the upstream CSV header (`head -n 1 data/raw/bettergov_flood_control.csv`), verify whether BetterGov.PH renamed or dropped a field, update `REQUIRED_BETTERGOV_COLUMNS` in `src/infrapulse/contracts.py` and `docs/SOURCE_TO_TARGET_MAPPING.md` together, and add a regression test before re-running.

### 3. DQ SLA gate failure (`DQSlaViolationError`)

- **Symptom:** `--enforce-sla` halts when `quarantine_rate_pct > 5.0%` or `silver_rows < 1`.
- **Triage:** Query `quarantine_projects` grouped by `rule_name` (`SELECT rule_name, COUNT(*) FROM quarantine_projects GROUP BY 1`) and inspect sample `raw_payload` JSON rows. Do not relax ADR-0002 thresholds without recording a superseding ADR.

### 4. AI evaluation regression failure

- **Symptom:** `infrapulse eval --check-baseline eval/baseline.json` reports `passed: false` (macro F1 or weighted F1 dropped by `> 0.01`).
- **Triage:** Inspect `error_samples` in the eval output to see which taxonomy class regressed, fix the classifier logic or prompt, and confirm all 150 rows pass before updating `eval/baseline.json`.
