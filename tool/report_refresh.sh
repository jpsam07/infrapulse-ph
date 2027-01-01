#!/usr/bin/env bash
# Keep one open GitHub issue for each outage of the data refresh, and close it when a refresh succeeds.
# Reads RESULT, RUN_URL, FAILED_STEP, and PROBLEM from the environment.
set -euo pipefail

label=data-refresh
issue=$(gh issue list --label "$label" --state open --limit 1 --json number --jq '.[0].number // empty')

if [[ $RESULT == success ]]; then
  [[ -z $issue ]] || gh issue close "$issue" --comment "The data refresh works again: $RUN_URL"
  exit 0
fi

body=$(mktemp)
trap 'rm -f "$body"' EXIT
{
  echo "The data refresh failed. The live site keeps its last good data."
  echo
  echo "- **Failed step:** $FAILED_STEP"
  echo "- **Run:** $RUN_URL"
  if [[ -n $PROBLEM ]]; then
    # shellcheck disable=SC2016 # These backticks are Markdown
    printf '\n```\n%s\n```\n' "${PROBLEM//\`/}"
  fi
  echo
  echo "The [runbook](https://github.com/$GITHUB_REPOSITORY/blob/main/docs/RUNBOOK.md#5-data-refresh-failure) says what to do."
} > "$body"

if [[ -n $issue ]]; then
  gh issue comment "$issue" --body-file "$body"
else
  gh label create "$label" --description "The scheduled data refresh is failing" --color B60205 --force
  gh issue create --title "The data refresh is failing" --label "$label" --body-file "$body"
fi
