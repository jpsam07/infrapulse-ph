# Repeatable builds receipt (2027-01-01)

> Source: `tests/test_repeatable_builds.py` and a local script on the live download, in a temporary DuckDB file
> Collected: 2027-01-01
> Published: 2027-01-01

## Full download

| Step | Result |
|---|---|
| First build with `enforce_sla=True` | 11.3 seconds, status `PASS`, batch `batch-20261231T230311Z`, which is the manifest's download time |
| Totals | 9,855 projects in Bronze, Silver, Gold, and history, 1,496 findings, PHP 547,603,497,105.14 |
| Second build of the same files | Row counts in every table except the run log, and the Gold total, were identical |
| Third build with 1,000 costs blanked | `DQSlaViolationError`: quarantine rate 10.15%, limit 5.00%. Silver, Gold, and history row counts and the Gold total did not change |

## Defects reproduced before the fix

- Three builds in the same second shared one batch ID, and builds in different seconds never did, whatever files they read.
- After a source changed from version A to B and back to A, the refresh could reuse the first download time, because it asked the published site before the local manifest. History would then have shown B as the newest version.
- A project removed from the source, or with its cost blanked, stayed in Silver and Gold with its old batch ID.
- After a failed gate, exports showed the findings and quarantine of the failed batch.
- The Dagster build did not enforce the gate.

## Not run

The container check (`tool/check_stack.sh`) and the browser tests.
