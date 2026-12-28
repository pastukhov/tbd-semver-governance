#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
git init -q -b main
git config user.name Test
git config user.email test@example.org
mkdir scripts bin
cp "$root/scripts/next_semver.py" scripts/
cat > bin/gh <<'MOCK'
#!/usr/bin/env bash
set -euo pipefail
[[ "$*" == *'repos/example/repo/releases'* ]] || exit 9
[[ "${FAIL_API:-0}" == 0 ]] || exit 2
printf '%s\n' "${RELEASES:-}"
MOCK
chmod +x bin/gh
export PATH="$tmp/bin:$PATH" GITHUB_REPOSITORY=example/repo
git commit -q --allow-empty -m 'docs: initial'
[[ -z "$(bash "$root/scripts/pending_release.sh")" ]]
git tag v0.1.0
git commit -q --allow-empty -m 'docs: more'
[[ "$(bash "$root/scripts/pending_release.sh")" == v0.1.0 ]]
RELEASES=v0.1.0 bash "$root/scripts/pending_release.sh" > output
[[ ! -s output ]]
if FAIL_API=1 bash "$root/scripts/pending_release.sh"; then
  echo 'API failure incorrectly accepted' >&2; exit 1
fi
echo 'release reconciliation tests passed'
