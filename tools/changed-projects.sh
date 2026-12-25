#!/usr/bin/env bash
# Intent: Print the projects that a pull request must validate, as a GitHub output line.
# Use: bash tools/changed-projects.sh <base commit>
# A change to the validator, the schema, or this workflow validates every project.
set -euo pipefail

base=$1
# `-z` stops git from quoting a name, so a folder with a bad name still reaches the validator.
changed=$(git diff -z --name-only --no-renames "$base...HEAD" | tr '\0' '\n')

if grep -qE '^(tools/|\.github/workflows/validate\.yml$)' <<<"$changed"; then
  names=$(ls projects)
else
  names=$(sed -n 's#^projects/\([^/]*\)/.*#\1#p' <<<"$changed" | sort -u)
fi

# A deleted project has no folder, so there is nothing to validate.
while IFS= read -r name; do
  if [ -d "projects/$name" ]; then echo "$name"; fi
done <<<"$names" | jq --raw-input --slurp --compact-output --raw-output '"projects=" + (split("\n") | map(select(. != "")) | tojson)'
