#!/usr/bin/env bash
# Put the last published site in a folder with a new run record, so an unchanged refresh needs no build.
# Exits with an error if that site is gone or is not the live one. The caller then does a full build.
# Usage: reuse_site.sh <URL of the live data folder> <new refresh.json> <site folder>
set -euo pipefail

live_data=$1 new_record=$2 site=$3
full_build() { echo "Full build needed: $1" >&2; exit 1; }

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

id=$(gh api "repos/$GITHUB_REPOSITORY/actions/artifacts?name=github-pages&per_page=1" \
  --jq '.artifacts[] | select((.expired | not) and .workflow_run.head_branch == "main") | .id')
[[ -n $id ]] || full_build "the last site artifact has expired."

gh api "repos/$GITHUB_REPOSITORY/actions/artifacts/$id/zip" > "$work/site.zip"
unzip -q "$work/site.zip" -d "$work"
mkdir "$work/site"
tar -xf "$work/artifact.tar" -C "$work/site"

curl -fsS --retry 3 -o "$work/live.json" "$live_data/refresh.json"
cmp -s "$work/live.json" "$work/site/data/refresh.json" || full_build "the last site artifact is not the live site."

cp "$new_record" "$work/site/data/refresh.json"
mkdir -p "$(dirname "$site")"
rm -rf "$site"
mv "$work/site" "$site"
