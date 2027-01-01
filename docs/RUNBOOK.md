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

`make full-refresh` runs `infrapulse build --enforce-sla`, `infrapulse sync-feedback` (Reverse ETL from `human_review_queue` to Gold overrides), `dbt build` (`75/75` checks), and `infrapulse export-bi --require-dbt`.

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

Protected endpoints (reviews, quarantine, LLM triage, retraining) need a key whenever one is set. The Docker image always requires one:

```bash
export INFRAPULSE_API_KEY="$(openssl rand -hex 32)"
curl -H "X-API-Key: $INFRAPULSE_API_KEY" http://127.0.0.1:8000/api/v1/review-queue
```

Docker Compose profiles. The first run writes random passwords and an API key to `.env`, which Git ignores:

```bash
make lakehouse-up       # Postgres 17 + pgvector, Dagster, MLflow OSS, Apache Superset, FastAPI
make observability-up   # Adds Marquez (OpenLineage) and Prometheus
curl -f http://127.0.0.1:8000/health
curl -f http://127.0.0.1:8000/ready
```

Calling `docker compose` directly needs the same file, so run `bash tool/init_env.sh` first.

### Replace the old default passwords

Stacks created before this change use a password that was published in this repository. `tool/init_env.sh` stops when it finds one. Give the existing database the new password from `.env`, then start as usual:

```bash
docker compose --profile lakehouse up -d --wait postgres
(. ./.env && echo "ALTER USER CURRENT_USER PASSWORD '$POSTGRES_PASSWORD'" | docker compose exec -T postgres sh -c 'psql -q -U "$POSTGRES_USER" -d "$POSTGRES_DB"')
make lakehouse-up
```

Superset also gets a new secret key. Users stay, but everyone must sign in again, and passwords saved in Superset database connections must be entered again.

### Check the whole stack

Run the whole pipeline in the containers and check that it used every service:

```bash
bash tool/check_stack.sh
```

The check runs in its own Compose project, `infrapulse-check`, and deletes it afterwards. It does not touch your containers, volumes, or `data/`.

Superset has no users at first. Create one, and enter the password when asked:

```bash
docker compose exec superset superset fab create-admin
```

### Build and explore data in the containers

Download the sources once, then run `medallion_pipeline_job` from the Dagster page at `http://127.0.0.1:3000`, or from a terminal:

```bash
uv run infrapulse fetch
docker compose exec dagster dagster job execute -m orchestration.dagster.definitions -j medallion_pipeline_job
```

#### Refresh the containers every week

The schedule is off by default. To check the live sources every Monday at 02:17 UTC:

1. Set `INFRAPULSE_REFRESH_SCHEDULE=on` in `.env`. Dagster refuses to load with any value other than `on` or `off`.
2. Run `make lakehouse-up`. This replaces the Dagster container. The schedule `weekly_refresh` is then listed as running.

Change the setting in `.env`, not on the Dagster page. A choice made on the page is lost when the container is replaced.

To check the sources now, start `weekly_refresh_job`:

```bash
docker compose exec dagster dagster job execute -m orchestration.dagster.definitions -j weekly_refresh_job
```

If nothing changed since the last export, the job succeeds and skips the pipeline. If a build fails, the next run tries it again. If a source changed too much, `source_files` fails and shows the old and new values. Review the file, then accept it and run the pipeline on it:

```bash
docker compose exec dagster infrapulse fetch --accept-sha256=<sha256>
docker compose exec dagster dagster job execute -m orchestration.dagster.definitions -j medallion_pipeline_job
```

#### Query the results

In Superset, open SQL Lab and choose the `InfraPulse Gold` connection. It reads the exported Parquet files by path:

```sql
SELECT region_key, sum(contract_cost_php) FROM '/app/data/exports/gold/obt_flood_control_serving.parquet' GROUP BY 1
```

Lineage appears in Marquez and the feature snapshot run in MLflow. If either is down, the build continues and the log says so.

On Linux, `tool/init_env.sh` sets `INFRAPULSE_USER` in `.env` so the containers can write to `data/` as you. If your `.env` is older, add the line yourself:

```bash
echo "INFRAPULSE_USER=$(id -u):$(id -g)" >> .env
```

### Database upgrades and the old SeaweedFS volume

The API container applies database migrations before it starts, and keeps existing reviews. If a migration fails, the API does not start: read `docker compose logs api`, and restore the backup if needed.

SeaweedFS was removed ([ADR-0019](adr/0019-remove-seaweedfs-opentofu-and-opa.md)). Nothing in this project stored files in it. If you did not either, delete its volume. Find its name with `docker volume ls`; it ends in `seaweedfs_data`.

### Back up before changing image versions

MLflow, Superset, and Marquez upgrade their own databases on start, and older versions may not read the result. Back up first:

```bash
make backup-volumes
```

This stops the stack and writes one archive per volume to `backups/<time>/`. The archives contain password hashes, so keep them private.

To go back, check out the commit with the old image versions, then replace each volume's contents. **This deletes the current contents of those volumes:**

```bash
backup=backups/20270101T120000   # the folder to restore
docker compose --profile lakehouse --profile observability down
docker compose --profile lakehouse --profile observability up --no-start
for file in "$backup"/*.tar.gz; do
  volume="$(basename "$file" .tar.gz)"
  docker run --rm -i -v "$volume:/volume" --entrypoint sh pgvector/pgvector:pg17 \
    -c 'find /volume -mindepth 1 -delete && tar -C /volume -xzf -' < "$file"
done
make observability-up
```

If the backup was made before you replaced the old default password, its database still has that password. Repeat [that step](#replace-the-old-default-passwords) before starting the stack.

## Releasing and rolling back

1. Merge the work into `dev`, then open a pull request from `dev` to `main`. It builds the site from live data and runs the browser tests without deploying.
2. Merge it. The Pages workflow deploys, then requests the live pages and fails if any is missing.
3. Tag `main` with the version in `pyproject.toml`.

To roll back, revert the merge on a `fix/` branch and promote it the same way. For a faster fix, open the last good run of the Pages workflow and choose **Re-run all jobs**: it rebuilds that commit with current source data.

## Incident response playbooks

### 1. Mid-pipeline crash after Bronze landing

- **Symptom:** `meta_pipeline_runs` contains a row with `status = 'FAILED'`, while `silver_flood_projects` remains untouched at the prior consistent state.
- **Recovery:** Re-run `uv run infrapulse build`. The same download always gets the same batch ID, so the rerun replaces that batch's rows and adds no duplicates. If `data/raw/manifest.json` is missing or describes another CSV, pass `--batch-id <failed-batch-id>`.

### 2. Upstream CSV schema drift (`SchemaDriftError`)

- **Symptom:** `infrapulse build` exits before Bronze ingestion citing missing required columns in `bettergov_flood_control.csv`.
- **Recovery:** Inspect the upstream CSV header (`head -n 1 data/raw/bettergov_flood_control.csv`), verify whether BetterGov.PH renamed or dropped a field, update `REQUIRED_BETTERGOV_COLUMNS` in `src/infrapulse/contracts.py` and `docs/SOURCE_TO_TARGET_MAPPING.md` together, and add a regression test before re-running.

### 3. DQ SLA gate failure (`DQSlaViolationError`)

- **Symptom:** `--enforce-sla` halts when `quarantine_rate_pct > 5.0%` or `silver_rows < 1`. Dagster builds always enforce this gate.
- **Impact:** Silver, Gold, and project history keep the last good batch. The failed batch stays in Bronze, `quarantine_projects`, `dq_findings`, and `meta_dq_runs`, so you can see why it failed.
- **Triage:** Take the batch ID from the error, query `SELECT rule_name, COUNT(*) FROM quarantine_projects WHERE batch_id = '<failed-batch-id>' GROUP BY 1`, and inspect sample `raw_payload` JSON rows. Do not relax ADR-0002 thresholds without recording a superseding ADR.

### 4. AI evaluation regression failure

- **Symptom:** `infrapulse eval --check-baseline eval/baseline.json` reports `passed: false` (macro F1 or weighted F1 dropped by `> 0.01`).
- **Triage:** Inspect `error_samples` in the eval output to see which taxonomy class regressed, fix the classifier logic or prompt, and confirm all 150 rows pass before updating `eval/baseline.json`.

### 5. Data refresh failure

- **Symptom:** An open issue labeled `data-refresh` names the failed step and links to the run. Later failures add comments, and the next good run closes it.
- **Impact:** A failure before the deploy step leaves the last good site online with older data. After 14 days without a check, the site warns its visitors.
- **Triage by failed step:**
  - **Fetch, with old and new values in the issue:** The source changed more than the limits in `contracts/bettergov_flood_control.odcs.yaml` allow. [Review and accept it](#accept-a-large-source-change), or wait for the publisher to fix it.
  - **Fetch, with another error:** Check that the URL in the error responds, then run the workflow again.
  - **Browser tests:** They read their expected totals from the published files, so a changed total does not fail them. A page shows something other than the data.
  - **Check the live site:** The new site is online, but a page is missing. Roll back as described above.

#### Accept a large source change

1. Download the file from the `url` in the source manifest, or from the publisher's repository. Check that the change is real.
2. Run `shasum -a 256 <file>` and compare the result with the SHA-256 in the issue.
3. On GitHub, open **Actions**, choose **Deploy Static Portfolio App (GitHub Pages)**, then **Run workflow** on `main`. Paste the SHA-256 and start it.

The hash accepts only that exact file. If the source changes again before the run, the limits still apply. A release also stops at this check, so accept the change before you merge into `main`.

#### Turn the weekly timer back on

GitHub stops scheduled workflows after 60 days without repository activity. No issue opens, because nothing runs. The site's 14-day warning is the sign.

1. Open **Actions**, choose the workflow, and select **Enable workflow**.
2. Select **Run workflow** to check the sources now.

### 6. Status source failure or a newer revision

- **Symptom, SHA-256:** `infrapulse fetch` says that `dpwh_transparency_details.parquet` has another SHA-256 than the data contract. The download was damaged, or the publisher replaced the file. Run it again. If it fails again, do not change the pin without the review below.
- **Symptom, original due date:** `infrapulse build` says that too few expiry dates match the ledger. The field may have changed its meaning. Silver and Gold keep the last good batch.
- **Symptom, missing file:** The manifest lists the file, but `data/raw` does not hold it. Run `uv run infrapulse fetch --always-build`.
- **Newer revision:** `newer_status_revision` in `data/raw/refresh.json` names it. The refresh never loads it by itself.

To load a newer revision, review it in a pull request:

1. Compare its columns, statuses, and number of flood-control contracts with the pinned file.
2. Check whether the flood-control records changed since the pinned revision, and choose the newest completion date among them as the reference date.
3. Update `revision`, `sha256`, `bytes`, `records`, and `reference_date` in `contracts/dpwh_contract_status.odcs.yaml`.
4. Run `uv run infrapulse fetch --always-build` and `make full-refresh`, and compare the new counts with [FINDINGS.md](FINDINGS.md).
