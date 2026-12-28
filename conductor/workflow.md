# Engineering Workflow

1. Work on short feature branches (`feat/m1-warehouse-quality`, `feat/m2-eval-ai-api`, `feat/m3-bi-docs-ci`).
2. Keep raw downloaded files and `.duckdb` artifacts gitignored; commit only lightweight real-data test fixtures for deterministic offline CI.
3. Run `uv run ruff check` and `uv run pytest` before every commit.
4. Inspect `git diff --cached` for secrets or private data before committing. Never push without explicit authorization.
