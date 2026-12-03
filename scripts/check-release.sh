#!/usr/bin/env bash
# Run inside the firmware source tree after updating feeds.
set -euo pipefail

state_file=$1
tag=$2
recipe_hash=$3

{
  source_sha=$(git rev-parse HEAD)
  printf 'source %s\n' "$source_sha"
  printf 'recipe %s\n' "$recipe_hash"
  for feed in feeds/*/.git; do
    if [[ -d "$feed" ]]; then
      directory=${feed%/.git}
      revision=$(git -C "$directory" rev-parse HEAD)
      printf '%s %s\n' "${directory##*/}" "$revision"
    fi
  done | LC_ALL=C sort
} > "$state_file"

build=true
if response=$(gh api "repos/$GITHUB_REPOSITORY/releases/tags/$tag" 2>&1); then
  if jq -e '.draft == false and
    ([.assets[] | select(.state == "uploaded") | .name]
      | any(endswith("-factory.bin")) and any(endswith("-sysupgrade.bin"))
      and any(endswith(".manifest")) and index("SHA256SUMS") != null
      and index("build.config") != null and index("source-state.txt") != null
      and index("source-coverage.json") != null)' <<< "$response" > /dev/null; then
    baseline=$(mktemp -d)
    trap 'rm -rf "$baseline"' EXIT
    gh release download "$tag" --repo "$GITHUB_REPOSITORY" --dir "$baseline" \
      --pattern source-state.txt --pattern source-coverage.json
    build=$(python3 "$GITHUB_WORKSPACE/scripts/source-coverage.py" check "$state_file" "$baseline")
  fi
elif [[ "$response" != *'(HTTP 404)'* ]]; then
  printf '%s\n' "$response" >&2
  exit 1
fi
printf 'build=%s\n' "$build" >> "$GITHUB_OUTPUT"
