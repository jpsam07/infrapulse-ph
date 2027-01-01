# The official image has no database drivers. This adds the one that reads the Parquet exports.
# DuckDB stays on 1.5: this driver does not support version 2, and Parquet reads the same in both.
FROM apache/superset:6.1.0

USER root
RUN . /app/.venv/bin/activate && uv pip install --no-cache duckdb==1.5.6 duckdb-engine==0.17.0
USER superset
