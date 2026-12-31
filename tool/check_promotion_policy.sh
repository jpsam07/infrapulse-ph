#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

ALLOWED_WORK_REGEX='^(feat|fix|docs|chore)/[a-z0-9][a-z0-9._-]*$'
ALLOWED_BRANCH_REGEX='^(main|dev|(feat|fix|docs|chore)/[a-z0-9][a-z0-9._-]*)$'

# CI Pull Request mode
if [[ -n "${GITHUB_BASE_REF:-}" && -n "${GITHUB_HEAD_REF:-}" ]]; then
    base="$GITHUB_BASE_REF"
    head="$GITHUB_HEAD_REF"
    if [[ "$base" == "main" ]]; then
        if [[ "$head" != "dev" ]]; then
            echo "check_promotion_policy.sh FAILED: PRs targeting 'main' must come from 'dev' (got '$head')." >&2
            exit 1
        fi
    elif [[ "$base" == "dev" ]]; then
        if [[ ! "$head" =~ $ALLOWED_WORK_REGEX && "$head" != dependabot/* ]]; then
            echo "check_promotion_policy.sh FAILED: PRs targeting 'dev' must come from feat|fix|docs|chore/<slug> or dependabot/* (got '$head')." >&2
            exit 1
        fi
    fi
    echo "check_promotion_policy.sh PASSED (PR mode: $head -> $base)"
    exit 0
fi

# Local repository mode
current_branch="$(git rev-parse --abbrev-ref HEAD)"
if [[ "$current_branch" == "HEAD" ]]; then
    if [[ "${GITHUB_ACTIONS:-}" == "true" ]]; then
        echo "check_promotion_policy.sh PASSED (CI detached HEAD)"
        exit 0
    fi
    echo "check_promotion_policy.sh FAILED: Detached HEAD is not allowed for local work." >&2
    exit 1
fi

if [[ ! "$current_branch" =~ $ALLOWED_BRANCH_REGEX ]]; then
    echo "check_promotion_policy.sh FAILED: Branch '$current_branch' does not match main, dev, or feat|fix|docs|chore/<slug>." >&2
    exit 1
fi

if ! git show-ref --verify --quiet refs/heads/main; then
    echo "check_promotion_policy.sh FAILED: Local branch 'main' is missing." >&2
    exit 1
fi

if ! git show-ref --verify --quiet refs/heads/dev; then
    echo "check_promotion_policy.sh FAILED: Local branch 'dev' is missing." >&2
    exit 1
fi

if [[ "$current_branch" == "main" ]]; then
    if [[ -n "$(git status --porcelain)" ]]; then
        echo "check_promotion_policy.sh FAILED: Direct uncommitted work on 'main' is forbidden. Cut a branch from 'dev'." >&2
        exit 1
    fi
fi

echo "check_promotion_policy.sh PASSED (branch='$current_branch', topology main/dev verified)"
