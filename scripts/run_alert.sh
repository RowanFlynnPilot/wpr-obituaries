#!/usr/bin/env bash
# Turn a failed run into an email, with no mail credentials to keep.
#
# A red run on the Actions tab reaches nobody (five went by in Dec. 2026). An
# issue assigned to the repository's owner does: GitHub emails an assignee
# about the issue and about every comment on it. So there is one open issue
# while runs are failing: opened on the first failure, commented on each
# further one, closed by the first run that succeeds.
#
#   run_alert.sh failed|ok     (needs GH_TOKEN with issues: write, RUN_URL, WORKFLOW)
set -euo pipefail

LABEL="run-failure"
STATE="$1"
open=$(gh issue list --label "$LABEL" --state open --json number --jq '.[0].number // empty')

if [ "$STATE" = "ok" ]; then
  if [ -n "$open" ]; then
    gh issue close "$open" --comment "Recovered: \"$WORKFLOW\" succeeded. $RUN_URL"
  fi
  exit 0
fi

if [ -n "$open" ]; then
  gh issue comment "$open" --body "Still failing: \"$WORKFLOW\" failed again. $RUN_URL"
else
  gh label create "$LABEL" --color B60205 --description "A scheduled run failed" --force
  gh issue create --label "$LABEL" --assignee "$OWNER" \
    --title "Obituaries: a run is failing" \
    --body "\"$WORKFLOW\" failed. Open the run to see which step and why: $RUN_URL

Until this is fixed the site may not be updating. This issue collects every failure and closes itself when a run succeeds."
fi
