## Why

The site refreshes itself every Monday, but nobody would know if a refresh failed, skipped, or published broken data. One brief server error stops the download, a source cut to one row passes every gate, and a rerun on a kept database leaves old rows behind. This breaks the "scheduled", "recoverable", and "truthful" production gates.

## What Changes

- The download retries temporary errors, and replaces the raw files only when all of them arrived and look plausible.
- Each refresh compares source versions and SHA-256 hashes with the published ones. If the sources and code are unchanged, it skips the build and records a no-op run.
- Large or backward changes in the source stop the refresh until a person accepts that exact file.
- Reruns with the same files change nothing. Projects that the publisher removes also leave Silver and Gold.
- A build that fails its quality gate no longer replaces Gold. The existing spec already requires this, but the code publishes first and raises the error afterwards.
- Browser tests read expected totals from the published data. Pages stop showing totals typed into the code.
- A failed refresh opens one GitHub issue, and the next good run closes it.
- The site shows when the source was last edited, last checked, and last published, and warns when checks have stopped.
- `Dagster` gets an optional weekly schedule that calls the same download code.

Non-goals: new data sources (the next phase), refreshes more often than weekly, alert rules and traces (phase 5), a `Dagster` schedule that deploys the public site, and artificial commits that keep GitHub's timer alive.

## Capabilities

### New Capabilities

- `scheduled-data-refresh`: download, compare, check, record, and report each refresh.

### Modified Capabilities

- `lakehouse-core-and-financial-integrity`: retries cover the live download, a failed gate is checked before Gold is replaced, and Silver matches the current source file.
- `orchestration-templates-and-spark-parity`: adds the optional weekly schedule.
- `storytelling-geospatial-and-public-docs`: adds data age and removes typed-in totals.

## Impact

- **Tier 1:** `fetch.py`, `ingest_dlt.py` (retry helper), `contracts.py`, `warehouse.py`, `export.py`, `cli.py`, the ODCS contract, `.github/workflows/deploy-pages.yml`, `web/src/`, `web/e2e/app.spec.ts`, the notebook's labels, and their tests.
- **Tier 2:** `orchestration/dagster/`, `docker-compose.yml`, and `tool/check_stack.sh`. Tier 1 still needs no Docker.
- **Permissions:** one workflow job may write issues, and the build job may read earlier workflow artifacts. No job may write code.
- **Dependencies:** none added.
- **Docs:** runbook, data guide, findings date, glossary, changelog, tracks, and wiki.
- **Behavior change:** kept databases drop projects that are no longer in the source. Their history stays in `silver_project_snapshots`.
