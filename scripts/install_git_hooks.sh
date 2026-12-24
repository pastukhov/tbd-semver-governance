#!/usr/bin/env bash
set -euo pipefail

repo_root="$(git rev-parse --show-toplevel 2>/dev/null || true)"
if [[ -z "$repo_root" ]]; then
  echo "run this script inside a git repository" >&2
  exit 1
fi

if git config --get core.hooksPath >/dev/null; then
  echo "custom core.hooksPath configured; integrate the validator there" >&2
  exit 1
fi

validator="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/validate_conventional_commit.sh"
[[ -x "$validator" ]] || { echo "missing executable validator: $validator" >&2; exit 1; }

hook_path="$(git rev-parse --git-path hooks/commit-msg)"
render_hook() {
  printf '%s\n' '#!/usr/bin/env bash' 'set -euo pipefail' ''
  if [[ "$validator" =~ ^[a-zA-Z0-9_./-]+$ ]]; then
    # Match the original installer for existing checkouts.
    printf '"%s" "$1"\n' "$validator"
  else
    printf '%q "$1"\n' "$validator"
  fi
}

if [[ -f "$hook_path" && -x "$hook_path" ]] && render_hook | cmp -s - "$hook_path"; then
  echo "commit-msg hook already installed"
  exit 0
fi
if [[ -e "$hook_path" || -L "$hook_path" ]]; then
  echo "preserving existing hook: $hook_path" >&2
  exit 1
fi

mkdir -p "$(dirname "$hook_path")"
set -C
render_hook > "$hook_path"
chmod +x "$hook_path"
echo "installed commit-msg hook: $hook_path"
