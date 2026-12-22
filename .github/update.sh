#!/usr/bin/env bash
# Builds the forecast and saves it when it changed.
# New forecasts come out at about 08:03 and 20:03 UTC, but GitHub often starts jobs hours late.
# So a job that starts up to three hours too early waits for the new forecast.
set -euo pipefail

FILE=${1:-data/latest.json}  # only a test gives another name
DUE=$((8 * 3600 + 180))      # seconds from the start of a run until it is published
EARLY=$((3 * 3600))          # wait when the next forecast is due within this time
LATE=3600                    # keep trying this long when a forecast is late
PAUSE=300

while true; do
  built=yes
  uv run --no-dev python -m pipeline.build || built=no

  git add "$FILE"
  if ! git diff --cached --quiet; then
    git config user.name "github-actions[bot]"
    git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
    git commit -m "Update forecast"
    git pull --rebase
    git push
    exit 0
  fi

  now=$(date -u +%s)
  since=$(((now - DUE) % 43200))
  left=$((43200 - since))
  expected=$((now - since - DUE))
  saved=$(date -u -d "$(jq -r .run "$FILE")" +%s)

  if ((left <= EARLY)); then
    echo "The next forecast is due in $((left / 60)) minutes. Waiting for it."
    sleep $((left + 60))
  elif ((since < LATE && saved < expected)); then
    echo "The new forecast is not ready. Trying again in $((PAUSE / 60)) minutes."
    sleep "$PAUSE"
  elif [[ $built == no ]]; then
    exit 1
  else
    echo "Already up to date"
    exit 0
  fi
  git pull --quiet --ff-only
done
