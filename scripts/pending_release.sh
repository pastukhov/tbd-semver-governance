#!/usr/bin/env bash
set -euo pipefail
latest="$(python3 scripts/next_semver.py --latest-tag)"
[[ -n "$latest" ]] || exit 0
published="$(gh api --paginate "repos/$GITHUB_REPOSITORY/releases" --jq '.[] | select(.draft == false) | .tag_name')"
if ! grep -Fxq -- "$latest" <<< "$published"; then
  printf '%s\n' "$latest"
fi
