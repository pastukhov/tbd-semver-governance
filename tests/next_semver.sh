#!/usr/bin/env bash
set -euo pipefail

script="$(cd "$(dirname "$0")/.." && pwd)/scripts/next_semver.py"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
git init -q -b main
git config user.name Test
git config user.email test@example.org
commit() { git commit -q --allow-empty -m "$1"; }
expect() {
  local actual
  actual="$("$script")"
  if [[ "$actual" != "$1" ]]; then
    echo "expected '$1', got '$actual'" >&2
    exit 1
  fi
  echo "ok: ${1:-no release}"
}

commit 'docs: initial'
expect ''
commit 'fix(ui): correct label'
expect v0.0.1
commit 'feat(api): new endpoint'
commit 'fix: adjust response'
expect v0.1.0
git tag -a v1.9.9 -m release
expect ''
git switch -qc unrelated
commit 'feat: unrelated'
git tag v9.0.0
git switch -q main
commit 'fix: repair'
git tag v2.0.0-rc.1
git tag v01.0.0
expect v1.9.10
commit 'feat: add export'
expect v1.10.0
git tag v1.10.0
commit 'docs: mention BREAKING CHANGE: in prose'
expect ''
commit 'feat: add format'
commit 'refactor(api)!: remove format'
expect v2.0.0
git tag v2.0.0
commit $'chore: migrate\n\nBREAKING CHANGE: old configs unsupported'
expect v3.0.0
git tag -a v3.0.0 -m release
expect ''
[[ "$("$script" --resume)" == v3.0.0 ]]
commit 'docs: update examples'
[[ -z "$("$script" --resume)" ]]

# Reconciliation discovers a tagged release even after a later docs-only commit.
[[ "$("$script" --latest-tag)" == v3.0.0 ]]
