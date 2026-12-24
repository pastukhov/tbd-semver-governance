#!/usr/bin/env bash
set -euo pipefail

installer="$(cd "$(dirname "$0")/.." && pwd)/scripts/install_git_hooks.sh"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
git init -q
"$installer"
"$installer"
echo 'fix: valid subject' > message
git hook run commit-msg -- message
echo 'invalid' > message
if git hook run commit-msg -- message 2>error; then exit 1; fi
grep -q 'invalid Conventional Commit' error
echo '# local customization' >> .git/hooks/commit-msg
if "$installer"; then exit 1; fi
grep -q 'local customization' .git/hooks/commit-msg
git config core.hooksPath custom
if "$installer"; then exit 1; fi
echo 'hook tests passed'
