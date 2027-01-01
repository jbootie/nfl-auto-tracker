#!/usr/bin/env bash
# Opens an issue assigned to the repository owner, or adds to it if one with the same title is open.
# scripts/alert.sh "Title" "What happened"   Runs in GitHub Actions. Needs GH_TOKEN with issues: write.
set -euo pipefail
title=$1
body="$2

Details: $GITHUB_SERVER_URL/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID"
open=$(gh issue list --state open --limit 100 --json number,title \
  | jq -r --arg t "$title" '[.[] | select(.title == $t)][0].number // empty')
if [ -n "$open" ]; then
  gh issue comment "$open" --body "$body"
else
  gh issue create --title "$title" --body "$body" --assignee "$GITHUB_REPOSITORY_OWNER"
fi
