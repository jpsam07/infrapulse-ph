# Tier 2 stack check receipt (2027-01-01)

GitHub Actions run 53056401868: volumes made with the v2.2.0 images, then upgraded and checked with `tool/check_stack.sh`.

| Service | Problem found | Older image affected |
|---|---|---|
| MLflow 3.19.0 | Workers killed at the 512 MB limit | No |
| Superset 6.1.0 | Login page returned HTTP 500 because its database was never created | Not checked |
| Marquez 0.51.1 | Built-in config hardcodes the database name, user, and password | Yes (0.50.0) |
| SeaweedFS 4.59 | Health check could not reach the master port | Yes (3.79) |

After the fixes all nine services were healthy. An S3 object, an MLflow experiment, a Superset user, and a PostgreSQL row from before the upgrade were still there. MLflow memory fell from 1,014 MB to 371 MB. The Superset image has no `duckdb_engine` package.

Python 3.15.3: 76 tests passed locally, 2 Spark tests not run.
