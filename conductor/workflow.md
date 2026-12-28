# Engineering workflow

Authoritative branching, commit, and verification rules live in [docs/GIT-WORKFLOW.md](../docs/GIT-WORKFLOW.md) and [AGENTS.md](../AGENTS.md).

Summary:
1. Promote strictly along `feat|fix|docs|chore/<slug> -> dev -> main`.
2. Keep raw downloaded files, `.duckdb` artifacts, `.knowledge/scratch/`, and `.knowledge/private/` gitignored.
3. Run `uv run ruff check .`, `uv run pytest -v`, `bash tool/check_docs.sh`, and `bash tool/check_promotion_policy.sh` before every commit.
4. Obtain explicit user approval before committing, merging, tagging, or pushing.
