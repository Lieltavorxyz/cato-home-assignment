#!/usr/bin/env bash
# Prints the services changed between a base commit and HEAD, as a JSON array.
#
#   services/<name>/...   affects only that service
#   *.md elsewhere        affects nothing
#   anything else         is shared (CI, Makefile, compose, tests), so affects every service
#
# Usage: scripts/affected-services.sh <base-commit>
set -euo pipefail
cd "$(dirname "$0")/.."

base="${1:-}"
all="$(ls services)"

if ! git cat-file -e "$base^{commit}" 2>/dev/null; then
  # No usable base, for example on the first push: build everything.
  affected="$all"
else
  # A separate assignment, so the script stops if git diff fails.
  changed="$(git diff --name-only --no-renames "$base" HEAD)"
  affected=""
  while IFS= read -r file; do
    case "$file" in
      "") ;;
      services/*/*) affected+="$(cut -d/ -f2 <<<"$file")"$'\n' ;;
      *.md) ;;
      *) affected="$all"; break ;;
    esac
  done <<<"$changed"
fi

# Skip services that were deleted, remove duplicates, and print JSON.
sort -u <<<"$affected" | while IFS= read -r service; do
  if [[ -n "$service" && -d "services/$service" ]]; then echo "$service"; fi
done | jq --raw-input --null-input --compact-output '[inputs]'
