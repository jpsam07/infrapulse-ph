# Automated public refresh receipt (2027-01-01)

> Source: `tests/test_refresh_workflow.py`, `actionlint`, `shellcheck`, and read-only calls to the GitHub API
> Collected: 2027-01-01
> Published: 2027-01-01

## Verified locally

- The workflow's own fetch script ran against stand-ins. A scheduled run builds when something changed, reuses the last site when nothing did, and builds if that site cannot be reused. A push always builds.
- Text that is not a SHA-256, such as `$(whoami)` and `--help`, is rejected.
- With a stand-in for `gh`, the first failure opens one labeled issue, a repeated failure comments on it, and a success closes it.
- Only the reporting job may write issues, and no job may write code.
- `actionlint` and `shellcheck` report nothing.

## Checked against the real repository

- `tool/reuse_site.sh` downloaded and unpacked the last `github-pages` artifact. It then asked for a full build, because the live site has no `data/refresh.json` yet.
- Site artifacts expired 1 day after they were made. The workflow now keeps them for 90 days. The design had assumed that was the default.

## Not run

The changed workflow itself has not run on GitHub. It needs a release to `main`.
