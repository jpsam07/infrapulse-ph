# Git workflow and promotion policy

InfraPulse PH follows a strict branch promotion model so `main` stays deployable at every commit while development and user acceptance testing (UAT) integrate cleanly on `dev`.

## Branch topology

| Branch | Purpose | Branches from | Merges into |
|---|---|---|---|
| `main` | Production and live portfolio release branch; tagged with Semantic Versioning (`vMAJOR.MINOR.PATCH`) | Initialized from verified M1 baseline (`342fa5f`) | None (release target) |
| `dev` | Development and UAT integration branch | `main` | `main` (only after full verification and UAT approval) |
| `feat/<slug>` | New capability or milestone slice | `dev` | `dev` |
| `fix/<slug>` | Defect fix | `dev` | `dev` |
| `docs/<slug>` | Documentation-only change | `dev` | `dev` |
| `chore/<slug>` | Tooling, harness, CI, or dependency update | `dev` | `dev` |
| `dependabot/*` | Automated dependency update | `dev` | `dev` |

Promotion path: `feat|fix|docs|chore/<slug> -> dev -> main`. Never merge a feature branch directly into `main`.

## Branch cleanup

Only `main`, `dev`, and branches with unfinished work should exist. After a branch is merged into `dev`:

1. GitHub deletes its remote branch when the pull request merges. Branch protection keeps `main` and `dev`.
2. Run `git fetch --prune origin`, then `git merge-base --is-ancestor <branch> origin/dev`. Continue only if it exits `0`, which proves that `dev` has every commit.
3. Check the branch's worktree, if it has one, for files worth keeping. Then run `git worktree remove <path>`.
4. Run `git branch -d <branch>`. Do not force it with `-D`.

Ask for approval before deleting any branch or worktree by hand.

## Mechanical enforcement

Run `bash tool/check_promotion_policy.sh` locally and in `.github/workflows/promotion-policy.yml` to verify:

- Branch naming matches allowed patterns (`main`, `dev`, `feat/*`, `fix/*`, `docs/*`, `chore/*`, and `dependabot/*` for pull requests).
- Direct commits to `main` are blocked unless promoting from `dev`.
- Pull requests targeting `main` originate from `dev`.

## Atomic commit standards

- Keep each commit focused on one logical change (target 100 to 300 lines where practical).
- Use conventional prefixes: `feat(scope):`, `fix(scope):`, `docs(scope):`, `test(scope):`, `chore(scope):`, `refactor(scope):`.
- Explain *why* the change exists in the commit body when the diff alone does not tell the full story.
- Separate refactors and formatting changes from behavior changes.

## Mandatory pre-commit checklist

Run and verify every item before requesting commit approval:

1. Inspect `git diff --cached` for secrets, private data, raw downloads, or `.duckdb` files.
2. Run `uv run ruff check .`.
3. Run `uv run pytest -v`.
4. Run `bash tool/check_docs.sh`.
5. Run `bash tool/check_promotion_policy.sh`.
6. When `.knowledge/` changed, run `check_evidence.py` against `.knowledge`.

## Approval gate

Never create commits, merge branches, create tags, configure remotes, or push without explicit user approval.
