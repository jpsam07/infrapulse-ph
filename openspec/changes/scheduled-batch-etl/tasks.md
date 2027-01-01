Each code task starts with a failing test that uses real fixture rows and no network.

## 1. Download safely

- [x] 1.1 Save the evidence in design.md under `.knowledge/raw/`, and record the headers of a real Open-Meteo HTTP 429 if one occurs
- [x] 1.2 Fix the retry helper (no retry on 4xx except 429, honor `Retry-After` and `X-RateLimit-Reset`, refuse waits over 120 seconds), use it for every live request, and verify with `uv run pytest -v -k fetch`
- [x] 1.3 Download to a temporary folder, validate, then swap, and verify that a failed source leaves every old file unchanged
- [x] 1.4 Record the CSV's Git commit, cost total, and newest edit date in the manifest, and verify the download still works when the version service is down

## 2. Compare and gate

- [x] 2.1 Compare with a previous manifest and report `changed` or `unchanged`, and verify that an unchanged run keeps the files and `fetched_at_utc`
- [x] 2.2 Add the plausibility limits to the ODCS contract and apply them before the swap, and verify truncated, older, and accepted files
- [x] 2.3 Write `refresh.json` with at most 52 runs, and verify both outcomes

## 3. Make builds repeatable

- [x] 3.1 Take the default batch ID and ingestion time from a matching manifest, and verify that two builds give equal counts in every table, and that A, B, A keeps three history periods
- [x] 3.2 Remove unlisted and newly quarantined projects from Silver, and verify the result equals a build in an empty database
- [x] 3.3 Enforce the SLA before `COMMIT` and in `Dagster`, and verify that a failed gate leaves Silver and Gold unchanged

## 4. Show current numbers

- [x] 4.1 Run the browser tests on the `dev` baseline before changing the site, because they have not run since Phases 0 to 2 were merged, and record any failure separately
- [x] 4.2 Replace typed-in source totals in the pages, chart labels, and notebook with published values, and date the named examples
- [x] 4.3 Read expected totals in `app.spec.ts` from the published files, and verify the tests pass on the full data and on a subset of real rows
- [x] 4.4 Show the three dates and the 14-day warning, and verify with a fixed browser clock in both themes

## 5. Automate the public refresh

- [x] 5.1 Update the Pages workflow: compare first, reuse the site artifact on a no-op, move the timer to 02:17 UTC, stop cancelling running refreshes, and add job time limits
- [x] 5.2 Add the manual input for an accepted SHA-256, passed through an environment variable, and verify that invalid text is rejected
- [x] 5.3 Add the issue job, and verify first failure, repeated failure, and recovery against a fake `gh` command

## 6. Automate the self-hosted refresh

- [x] 6.1 Add the download asset, job, and schedule, and verify offline that an unchanged run skips the pipeline and that a failed build is retried
- [x] 6.2 Add `INFRAPULSE_REFRESH_SCHEDULE` to Compose, and verify both settings in `tool/check_stack.sh` without a live download

## 7. Finish

- [x] 7.1 Update the production gates in `docs/DESIGN-TRADEOFFS.md`, including its claim that reruns are already idempotent, and the runbook (accept a change, re-enable the timer, read the issue), data guide, findings date, glossary, changelog, tracks, and wiki, and verify the docs and evidence checks pass
- [x] 7.2 Run `make verify`, `openspec validate --all --strict`, the browser tests, and `tool/check_stack.sh`, and verify all pass locally and in CI
- [ ] 7.3 After release, start the workflow by hand and verify a no-op on the live site, then verify the next Monday run
