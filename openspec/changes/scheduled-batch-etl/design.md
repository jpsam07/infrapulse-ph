## Context

See proposal.md for motivation. Each finding was checked on `dev` at `55170c0` on 2027-01-01.

| Finding | Status | Evidence |
|---|---|---|
| The live download never retries | Verified | `fetch_all` raised on the first simulated 503. Only a test calls `fetch_with_backoff` |
| A failed download leaves mixed files | Verified | After that 503, the folder held the new CSV beside the old manifest |
| The retry helper is not ready for live use | Verified | It requested a 404 four times, and cut `Retry-After: 60` to 5 seconds |
| Rate limits happen in practice | Verified | The second of two real downloads got HTTP 429 from Open-Meteo on its first request. Its limit is 600 calls a minute for each address, and one of the 8 requests in a download costs about 31. Shared addresses, such as cloud servers, use up the limit faster |
| A truncated source passes | Verified | A one-row CSV built with `enforce_sla=True` and returned `WARN` |
| A failed gate still replaces Gold | Verified | After `DQSlaViolationError`, the Gold total had moved from PHP 255,681,599.40 to PHP 183,306,600.40. The check runs after `COMMIT` |
| `Dagster` does not enforce the gate | Verified | `run_duckdb_awap_warehouse` does not pass `enforce_sla` |
| Reruns add rows | Verified | A second identical build doubled Bronze from 5 to 10 rows, and findings from 4 to 8. Silver and Gold stayed at 5 |
| Removed projects stay | Verified | After one of 5 rows was removed, the kept database had 5 projects and a new one had 4 |
| Totals are typed into tests and pages | Verified | `app.spec.ts` expects 9,855, 9,698, 770, 60, and PHP 547.60B. `StoryView.tsx`, `storyCharts.ts`, `StartHereBanner.tsx`, `OverviewView.tsx`, and the notebook also contain source totals |
| The weekly timer has never run | Verified, not a defect | The timer reached `main` on Monday 2026-12-28 at 09:06 UTC, after that day's 02:00 run. The first run is due on 2027-01-04 |
| GitHub stops timers after 60 days without repository activity | Verified | [GitHub documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule), which also says runs can be late at the start of an hour |

The live CSV still has the hash recorded on 2026-12-28 (`92a44891...`), with 9,855 rows, 9,698 contracts, and PHP 547,603,497,105.14. Most weekly runs should therefore be no-ops.

All four sources gave the same hashes on 2027-01-01 at 07:25 UTC as the manifest on the live site from 2026-12-31 at 23:03 UTC, although the two downloads ran on different machines. Hashes are therefore a usable test for change.

Unknown: whether Open-Meteo revises its 2021 to 2024 records over longer periods, and whether its HTTP 429 responses include `Retry-After`. Its normal responses include `X-RateLimit-Reset`.

## Goals / Non-Goals

**Goals:** one download path for the command line, GitHub Actions, and `Dagster`. Bad data never replaces good data. Silence is visible.

**Non-Goals:** incremental download. The CSV is under 9 MB, and the publisher offers only the full file.

## Decisions

### Check the files before they replace the old ones

`refresh_sources` downloads, validates, and compares with the published manifest before it writes anything. It then writes all files to a temporary folder and swaps them in. Every later step, in every runner, reads files that already passed. If nothing changed, the old files and manifest stay, including `fetched_at_utc`.

- **Alternative, check totals after the build:** covers derived numbers too, but a kept database would already hold the bad rows.

### Wait as long as the server asks

Retries wait for `Retry-After`, or else until `X-RateLimit-Reset`, up to 120 seconds. Without either header, the waits grow and add up to more than 60 seconds, so they outlast a one-minute limit. The current helper gives up after at most 15 seconds of waiting. A longer requested wait, such as an hourly limit, fails the run.

### Hashes decide, versions explain

The CSV is downloaded at the newest Git commit that changed it, so a manifest can be reproduced later. If GitHub's API does not answer, the download uses `main` and records no version. Equality is always decided by SHA-256.

### Plausibility limits live in the data contract

The refresh stops when, compared with the last published data:

| Check | Limit |
|---|---|
| Project count | More than 5% up or down |
| Total contract cost | More than 10% up or down |
| Regions, provinces, or rainfall records | Any decrease |
| Newest source edit date | Earlier than before |

These are starting values: the source has not changed since monitoring began, so there is no history to fit. A person accepts a real change by starting the workflow with the SHA-256 of the file they reviewed. Accepting a hash cannot let a different file through.

### The live site holds the previous state

The published site already contains the manifest in `data/summary.json`. A new `data/refresh.json` adds the commit, the last check, the last publish, and up to 52 recent runs.

On a no-op, the workflow takes the last site artifact, replaces only `refresh.json`, and deploys it. The artifact is used only if its own `refresh.json` matches the live one. Otherwise, or if it has expired, the workflow does a full build. The workflow keeps artifacts for 90 days, because the default for a Pages artifact is 1 day, and each weekly run makes a new one.

- **Alternative, rebuild every week:** simplest, but it replaces verified output for no reason, and a no-op run would mean nothing.
- **Alternative, commit each run to a branch:** gives permanent history, but lets a workflow write to the repository.

Pushes and pull requests always build. If the live site cannot be read, they warn and continue, so a broken site can be repaired. A scheduled run fails instead.

### Identify a build by its download

The default batch ID and ingestion time come from the manifest's `fetched_at_utc`, if the manifest's hash matches the CSV. The same files then replace their own batch, and a source that changes and later changes back still gets three separate history entries. Without a matching manifest, the current time is used as before.

### Silver matches the current file

The source is a full list each time, so Silver deletes projects that the current file lacks or that are now quarantined. This happens in the existing transaction. The history tables keep the last known version of a removed project, and `is_current` there means "latest known", not "still listed".

- **Alternative, mark removed rows:** every Gold query would need a new filter. Revisit if the site needs to show removals.

### One issue for each outage

A final job looks for an open issue labeled `data-refresh`. On failure, it comments on that issue or opens one, with the failed step, run link, and, for an implausible change, the values and file hash. On success, it closes the issue. It runs only for scheduled and manual runs, because the author already sees a failed push. New pushes wait for a running refresh instead of cancelling it, so a cancelled run is a real problem.

### Make a stopped timer visible

If GitHub disables the timer, no run can report it. The visitor's browser compares the last check with today's date and shows a warning after 14 days, which means two missed runs. The runbook explains how to turn the timer on again. The run moves from 02:00 to 02:17 UTC on Mondays, away from the busy start of the hour.

- **Alternative, automatic commits to keep the timer alive:** works around a GitHub policy and adds noise to the history.

### The Dagster schedule is off by default

Setting `INFRAPULSE_REFRESH_SCHEDULE=on` in `.env` enables it. A setting is needed because `DAGSTER_HOME` is not on a volume, so a choice made on the `Dagster` page would be lost with the container. A new download asset calls `refresh_sources`, and later steps are skipped when nothing changed. The existing `medallion_pipeline_job` stays offline and keeps working on files already present.

## Risks / Trade-offs

- [Open-Meteo may revise old records] → The site is rebuilt with the new values, which is correct. If revisions turn out to be frequent and tiny, compare rounded values instead.
- [The first run has no earlier cost total or edit date] → Compare hashes and record counts from `summary.json`, and record which checks did not run.
- [A large real change stops the refresh] → The old site stays online, and the issue says how to accept the change.
- [Story text names specific contracts] → Numbers come from the data. Named examples stay as dated findings, and the browser tests check that their contracts still exist.
- [The warning depends on the visitor's clock] → Acceptable for a 14-day limit.

## Migration Plan

1. Merge into `dev`, then release to `main`. The push does a full build and publishes the first `refresh.json`.
2. Start the workflow by hand once. It should record a no-op.
3. Check the next Monday run.

Kept databases need no migration. The next build removes projects that are no longer in the source. To roll back, revert the merge as the runbook describes.

No ADR is proposed: each choice can be reversed in one pull request.
